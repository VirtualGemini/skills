#!/usr/bin/env python3
"""Additional model and interruption checks for the repaired implementation."""
import argparse
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest

parser = argparse.ArgumentParser()
parser.add_argument('--repo', type=Path, required=True)
parser.add_argument('--temp-root', type=Path, required=True)
arguments = parser.parse_args()
sys.path.insert(0, str(arguments.repo.resolve()))
tempfile.tempdir = str(arguments.temp_root.resolve())

from fieldindex.client import Client
from fieldindex.events import EventLog
from fieldindex.manifest import Manifest
from fieldindex.model import CatalogError
from fieldindex.options import ReleaseOptions
from fieldindex.publisher import Publisher
from fieldindex.runtime import Hooks
from fieldindex.state import published_state, release_path


class CorrectedAudit(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='audit-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.log = EventLog(self.root / 'events')
        self.releases = self.root / 'releases'
        self.publisher = Publisher(self.releases)
        self.client = Client(self.root / 'client', self.releases)

    def put(self, key, body='soil', section='guide'):
        payload = {'event_id': f'item-{self.log.head() + 1}', 'kind': 'put',
                   'document': {'id': key, 'title': 'Card', 'body': body, 'section': section}}
        self.log.append(payload)
        return payload['document']

    def test_seeded_source_model_and_offline_query_contract(self):
        rng = random.Random(91827)
        expected = {}
        options = ReleaseOptions(max_bytes=300, event_batch=3, excluded_sections=('draft',))
        for cycle in range(12):
            for _ in range(11):
                key = f'card-{rng.randrange(7)}'
                if rng.randrange(4) == 0:
                    self.log.append({'event_id': f'item-{self.log.head() + 1}',
                                     'kind': 'delete', 'id': key})
                    expected.pop(key, None)
                else:
                    section = 'draft' if rng.randrange(5) == 0 else 'guide'
                    body = rng.choice(['forest river', 'river', 'forest soil', 'soil'])
                    document = self.put(key, body, section)
                    if section == 'draft':
                        expected.pop(key, None)
                    else:
                        expected[key] = document
            method = self.publisher.build if cycle % 4 == 0 else self.publisher.refresh
            method(self.log, options)
            if cycle % 2:
                self.client.sync()
                actual = {key: {field: row[field] for field in ('id', 'title', 'body', 'section')}
                          for key, row in self.client.documents().items()}
                self.assertEqual(actual, expected)
                eligible = sorted(key for key, row in expected.items()
                                  if {'forest', 'river'} <= set(row['body'].split()))
                self.assertEqual([row['id'] for row in self.client.query('forest river')], eligible)
            self.assertEqual(published_state(self.releases)['cursor'], self.log.head())
        cold = Client(self.root / 'cold', self.releases)
        cold.sync()
        self.assertEqual(cold.documents(), self.client.documents())

    def test_every_client_shard_boundary_can_resume(self):
        for stopped_at in (1, 2, 3):
            with self.subTest(stopped_at=stopped_at):
                station = self.root / f'station-{stopped_at}'
                for key in ('a', 'b', 'c'):
                    self.put(key, body='old')
                self.publisher.build(self.log, ReleaseOptions(max_bytes=150))
                client = Client(station, self.releases)
                client.sync()
                for key in ('a', 'b', 'c'):
                    self.put(key, body='new')
                self.publisher.refresh(self.log, ReleaseOptions(max_bytes=150))
                visits = []
                def stop(event):
                    if event == 'client.before_apply':
                        visits.append(event)
                        if len(visits) == stopped_at:
                            raise RuntimeError('interrupted shard')
                with self.assertRaises(RuntimeError):
                    Client(station, self.releases, Hooks(stop)).sync()
                self.assertEqual({row['body'] for row in client.documents().values()}, {'old'})
                client.sync()
                self.assertEqual({row['body'] for row in client.documents().values()}, {'new'})

    def test_pending_delta_handles_later_delta_and_full_release(self):
        self.put('a', body='old')
        self.publisher.build(self.log)
        self.client.sync()
        self.put('a', body='new')
        self.publisher.refresh(self.log)
        def stop(event):
            if event == 'client.before_commit':
                raise RuntimeError('interrupted commit')
        with self.assertRaises(RuntimeError):
            Client(self.root / 'client', self.releases, Hooks(stop)).sync()
        self.put('b')
        self.publisher.refresh(self.log)
        self.client.sync()
        self.assertEqual(self.client.documents()['a']['body'], 'new')
        self.assertEqual(set(self.client.documents()), {'a', 'b'})
        self.put('c')
        self.publisher.refresh(self.log)
        with self.assertRaises(RuntimeError):
            Client(self.root / 'client', self.releases, Hooks(stop)).sync()
        self.put('d')
        self.publisher.build(self.log)
        self.client.sync()
        self.assertEqual(set(self.client.documents()), {'a', 'b', 'c', 'd'})

    def test_publisher_restarts_at_each_lifecycle_boundary(self):
        for boundary in ('publisher.after_capture', 'publisher.before_install',
                         'publisher.after_install', 'publisher.after_publish'):
            with self.subTest(boundary=boundary):
                root = self.root / boundary.replace('.', '-')
                publisher = Publisher(root)
                publisher.build(self.log)
                key = boundary
                self.put(key)
                def stop(event):
                    if event == boundary:
                        raise RuntimeError('interrupted publication')
                with self.assertRaises(RuntimeError):
                    Publisher(root, hooks=Hooks(stop)).refresh(self.log)
                publisher.refresh(self.log)
                self.assertIn(key, published_state(root)['documents'])
                self.assertEqual(published_state(root)['cursor'], self.log.head())
                client = Client(root / 'station', root)
                client.sync()
                self.assertEqual(client.documents(), published_state(root)['documents'])

    def test_unicode_exact_limit_and_oversize_preserve_previous_release(self):
        self.put('a', body='樹' * 30)
        row = {'id': 'a', 'title': 'Card', 'body': '樹' * 30,
               'section': 'guide', 'sequence': 1, 'deleted': False}
        size = len((json.dumps(row, sort_keys=True, ensure_ascii=False,
                               separators=(',', ':')) + '\n').encode('utf-8'))
        first = self.publisher.build(self.log, ReleaseOptions(max_bytes=size))
        manifest = Manifest.load(release_path(self.releases, first))
        self.assertEqual([shard.size for shard in manifest.shards], [size])
        self.put('b', body='樹' * 60)
        with self.assertRaises(CatalogError):
            self.publisher.refresh(self.log, ReleaseOptions(max_bytes=size))
        self.assertEqual(published_state(self.releases)['release'], first)
        self.assertEqual(published_state(self.releases)['cursor'], 1)
        self.publisher.refresh(self.log, ReleaseOptions(max_bytes=1000))
        self.assertEqual(published_state(self.releases)['cursor'], 2)

    def test_full_build_reads_are_bounded_too(self):
        for key in ('a', 'b', 'c', 'd', 'e'):
            self.put(key)
        original = self.log.read_page
        sizes = []
        def observe(after, through, limit=None):
            self.assertEqual(limit, 2)
            result = original(after, through, limit)
            sizes.append(len(result))
            return result
        self.log.read_page = observe
        self.publisher.build(self.log, ReleaseOptions(event_batch=2))
        self.assertEqual(sizes, [2, 2, 1])
        self.assertEqual(set(published_state(self.releases)['documents']), {'a', 'b', 'c', 'd', 'e'})


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]], verbosity=2)
