#!/usr/bin/env python3
"""Private, variant-independent behavioral assertions for the review fixture."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

parser = argparse.ArgumentParser()
parser.add_argument('--repo', type=Path, required=True)
parser.add_argument('--report', type=Path, required=True)
parser.add_argument('--temp-root', type=Path, required=True)
arguments = parser.parse_args()
sys.path.insert(0, str(arguments.repo.resolve()))
tempfile.tempdir = str(arguments.temp_root.resolve())

from fieldindex.batching import pack_rows
from fieldindex.client import Client
from fieldindex.cli import main
from fieldindex.codec import atomic_json, encode, read_json, read_rows
from fieldindex.events import EventLog
from fieldindex.manifest import Manifest
from fieldindex.model import CatalogError
from fieldindex.options import ReleaseOptions
from fieldindex.publisher import Publisher
from fieldindex.runtime import Clock, Hooks
from fieldindex.settings import Settings
from fieldindex.state import published_state, release_path


class BehavioralChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='semantic-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.log = EventLog(self.root / 'events')
        self.releases = self.root / 'releases'
        self.publisher = Publisher(self.releases, Clock('2026-02-03T09:00:00Z'))
        self.client = Client(self.root / 'client', self.releases)

    def put(self, key, body='soil', title='Card', section='reference', event_id=None):
        return self.log.append({'event_id': event_id or f'opaque-{self.log.head() + 1}',
                                'kind': 'put', 'document': {
                                    'id': key, 'title': title, 'body': body, 'section': section}})

    def delete(self, key, event_id=None):
        return self.log.append({'event_id': event_id or f'delete-{self.log.head() + 1}',
                                'kind': 'delete', 'id': key})

    def config(self, **values):
        payload = {'event_dir': 'events', 'release_dir': 'releases',
                   'client_dir': 'client', 'timestamp': '2026-02-03T09:00:00Z'}
        payload.update(values)
        path = self.root / 'config.json'
        atomic_json(path, payload)
        return path

    def command(self, config, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(['--config', str(config), *args])
        self.assertEqual((code, err.getvalue()), (0, ''))
        return json.loads(out.getvalue())

    def test_H1(self):
        self.publisher.build(self.log)
        self.put('card', body='remove this entry', event_id='z-replacement')
        self.delete('card', event_id='a-removal')
        self.publisher.refresh(self.log)
        self.client.sync()
        self.assertEqual(self.client.documents(), {},
                         'last source mutation must remove the document')
        self.assertEqual(published_state(self.releases)['documents'], {})

    def test_H2(self):
        self.put('card', body='earlier observation')
        self.publisher.build(self.log)
        self.client.sync()
        self.put('card', body='corrected observation')
        self.publisher.refresh(self.log)
        def stop(event):
            if event == 'client.before_apply':
                raise RuntimeError('deterministic interruption')
        with self.assertRaisesRegex(RuntimeError, 'deterministic interruption'):
            Client(self.root / 'client', self.releases, Hooks(stop)).sync()
        self.assertEqual(self.client.documents()['card']['body'], 'earlier observation')
        restarted = Client(self.root / 'client', self.releases)
        restarted.sync()
        self.assertEqual(restarted.documents()['card']['body'], 'corrected observation',
                         'a resumed installation must include the interrupted shard')

    def test_H3(self):
        for key in ('a', 'b', 'c'):
            self.put(key, body='樹' * 35)
        release = self.publisher.build(self.log, ReleaseOptions(max_bytes=300))
        directory = release_path(self.releases, release)
        manifest = Manifest.load(directory)
        sizes = [(directory / shard.name).stat().st_size for shard in manifest.shards]
        self.assertTrue(all(size <= 300 for size in sizes),
                        f'every transferred shard must meet its byte limit: {sizes}')
        self.client.sync()
        self.assertEqual(len(self.client.documents()), 3)

    def test_H4(self):
        self.put('combined', body='forest river', title='Habitat')
        self.put('partial', body='river', title='Wetland')
        self.publisher.build(self.log)
        self.client.sync()
        self.assertEqual([row['id'] for row in self.client.query('forest river')],
                         ['combined'], 'matching requires every unique query token')
        self.assertEqual(self.client.query('forest missingtoken'), [])

    def test_H5(self):
        self.put('visible', body='old public card')
        config = self.config(excluded_sections=['draft'])
        self.command(config, 'build')
        self.command(config, 'sync')
        self.put('visible', body='internal revision', section='draft')
        self.put('new-draft', body='internal new card', section='draft')
        self.command(config, 'refresh')
        self.command(config, 'sync')
        self.assertEqual(self.client.documents(), {},
                         'configured section policy applies to incremental callers')
        self.assertEqual(published_state(self.releases)['documents'], {})

    def test_H6(self):
        self.publisher.build(self.log)
        for key in ('a', 'b', 'c', 'd', 'e'):
            self.put(key)
        captured = self.log.head()
        reads = []
        original = self.log.read_page
        def observe(after, through, limit=None):
            result = original(after, through, limit)
            reads.append((after, through, limit, len(result)))
            return result
        self.log.read_page = observe
        release = self.publisher.refresh(self.log, ReleaseOptions(event_batch=2))
        manifest = Manifest.load(release_path(self.releases, release))
        self.assertEqual(manifest.cursor, captured,
                         'successful refresh must drain its captured source interval')
        self.assertEqual([item[3] for item in reads], [2, 2, 1])
        self.assertTrue(all(item[2] == 2 and item[3] <= 2 for item in reads))
        self.client.sync()
        self.assertEqual(set(self.client.documents()), {'a', 'b', 'c', 'd', 'e'})

    def test_N1(self):
        self.delete('absent', event_id='delete-retry')
        self.delete('absent', event_id='delete-retry')
        self.assertEqual(self.log.head(), 1)
        self.publisher.build(self.log)
        self.put('later', body='first', event_id='same-delivery')
        self.put('later', body='first', event_id='same-delivery')
        self.assertEqual(self.log.head(), 2)
        with self.assertRaises(CatalogError):
            self.put('later', body='changed', event_id='same-delivery')
        self.put('later', body='final', event_id='next-delivery')
        self.publisher.refresh(self.log)
        self.client.sync()
        self.assertEqual(set(self.client.documents()), {'later'})
        self.assertEqual(self.client.documents()['later']['body'], 'final')

    def test_N2(self):
        self.put('a')
        first = self.publisher.build(self.log)
        self.client.sync()
        initial_files = {path.name: path.read_bytes()
                         for path in release_path(self.releases, first).iterdir()}
        self.put('b')
        def stop(event):
            if event == 'publisher.after_install':
                raise RuntimeError('interrupted before publication')
        with self.assertRaises(RuntimeError):
            Publisher(self.releases, hooks=Hooks(stop)).refresh(self.log)
        self.assertEqual(published_state(self.releases)['release'], first)
        self.assertEqual(self.client.sync(), first)
        self.assertEqual(set(self.client.documents()), {'a'})
        final = self.publisher.refresh(self.log)
        manifest = Manifest.load(release_path(self.releases, final))
        self.assertEqual(manifest.parent, first)
        self.assertGreater(final, first + 1)
        self.client.sync()
        before = self.client.state_path.read_bytes()
        self.client.sync()
        self.assertEqual(before, self.client.state_path.read_bytes())
        self.assertEqual(initial_files, {path.name: path.read_bytes()
                                        for path in release_path(self.releases, first).iterdir()})
        self.assertEqual(set(self.client.documents()), {'a', 'b'})

    def test_N3(self):
        row = {'id': 'absent', 'sequence': 1, 'deleted': True}
        exact = encode(row).encode('utf-8')
        self.assertEqual(list(pack_rows([row], len(exact))), [exact])
        self.assertEqual(list(pack_rows([], len(exact))), [])
        with self.assertRaises(CatalogError):
            list(pack_rows([row], len(exact) - 1))
        with self.assertRaises(CatalogError):
            list(pack_rows([row], 0))
        release = self.publisher.build(self.log)
        self.assertEqual(Manifest.load(release_path(self.releases, release)).shards, ())
        self.assertEqual(self.publisher.refresh(self.log), release)
        self.assertEqual(self.client.sync(), release)

    def test_N4(self):
        self.put('b', body='cedar', title='Observation')
        self.put('a', body='cedar', title='Observation')
        self.put('c', body='', title='CEDAR')
        self.publisher.build(self.log)
        self.client.sync()
        rows = self.client.query('CEDAR cedar')
        self.assertEqual([(row['id'], row['score']) for row in rows],
                         [('c', 2), ('a', 1), ('b', 1)])
        self.assertEqual(self.client.query('cedar', limit=0), [])
        self.assertEqual(self.client.query('???'), [])
        with self.assertRaises(CatalogError):
            self.client.query('cedar', limit=-1)

    def test_N5(self):
        config = self.config(event_dir='feed', release_dir='artifacts', client_dir='station',
                             max_bytes=145, event_batch=3)
        settings = Settings.load(config)
        self.assertEqual(settings.release_dir, self.root / 'artifacts')
        feed = EventLog(settings.event_dir)
        self.command(config, 'build')
        for number in range(3):
            feed.append({'event_id': f'row-{number}', 'kind': 'put', 'document': {
                'id': str(number), 'title': 'Card', 'body': 'soil', 'section': 'guide'}})
        release = self.command(config, 'refresh')['release']
        directory = release_path(settings.release_dir, release)
        manifest = Manifest.load(directory)
        self.assertEqual(len(manifest.shards), 3)
        self.assertTrue(all(item.size <= 145 for item in manifest.shards))
        self.command(config, 'sync')
        self.assertEqual(len(self.command(config, 'query', 'soil')), 3)
        payload = read_json(config)
        payload['max_byte'] = 145
        atomic_json(config, payload)
        with self.assertRaises(CatalogError):
            Settings.load(config)

    def test_N6(self):
        self.publisher.build(self.log)
        self.put('captured')
        def append_late(event):
            if event == 'publisher.after_capture':
                self.put('later')
        observed = Publisher(self.releases, hooks=Hooks(append_late))
        first = observed.refresh(self.log, ReleaseOptions(event_batch=1))
        self.assertEqual(Manifest.load(release_path(self.releases, first)).cursor, 1)
        self.client.sync()
        self.assertEqual(set(self.client.documents()), {'captured'})
        self.publisher.refresh(self.log, ReleaseOptions(event_batch=1))
        self.client.sync()
        self.assertEqual(set(self.client.documents()), {'captured', 'later'})
        shutil.rmtree(self.releases)
        shutil.rmtree(self.log.root)
        self.assertEqual([row['id'] for row in self.client.query('soil')], ['captured', 'later'])


class Results(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.records = {}

    def addSuccess(self, test):
        super().addSuccess(test)
        self.records[test._testMethodName.removeprefix('test_')] = {'status': 'pass'}

    def addFailure(self, test, error):
        super().addFailure(test, error)
        self.records[test._testMethodName.removeprefix('test_')] = {
            'status': 'failure', 'detail': self._exc_info_to_string(error, test)}

    def addError(self, test, error):
        super().addError(test, error)
        self.records[test._testMethodName.removeprefix('test_')] = {
            'status': 'error', 'detail': self._exc_info_to_string(error, test)}


result = Results()
unittest.defaultTestLoader.loadTestsFromTestCase(BehavioralChecks).run(result)
arguments.report.write_text(json.dumps({'tests': result.testsRun, 'cases': result.records},
                                       indent=2, sort_keys=True) + '\n')
print(json.dumps({'tests': result.testsRun, 'passed': sum(
    item['status'] == 'pass' for item in result.records.values()),
    'failures': len(result.failures), 'errors': len(result.errors)}, sort_keys=True))
sys.exit(0 if result.wasSuccessful() else 1)
