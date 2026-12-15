#!/usr/bin/env python3
"""Run baseline setup and proposed-version installation in separate processes."""
import argparse
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
parser.add_argument('--repo', type=Path, required=True)
parser.add_argument('--state', type=Path, required=True)
parser.add_argument('--mode', choices=('prepare', 'verify'), required=True)
args = parser.parse_args()
sys.path.insert(0, str(args.repo.resolve()))

from fieldindex.client import Client
from fieldindex.events import EventLog
from fieldindex.publisher import Publisher

log = EventLog(args.state / 'events')
publisher = Publisher(args.state / 'releases')
warm = Client(args.state / 'warm', args.state / 'releases')
cold = Client(args.state / 'cold', args.state / 'releases')


def put(key, body):
    log.append({'event_id': f'entry-{log.head() + 1}', 'kind': 'put',
                'document': {'id': key, 'title': 'Card', 'body': body, 'section': 'guide'}})


if args.mode == 'prepare':
    put('a', 'first')
    put('b', 'second')
    publisher.build(log)
    warm.sync()
    assert 'pending' not in warm._load()
else:
    before = warm.state_path.read_bytes()
    warm.sync()
    assert warm.state_path.read_bytes() == before
    assert set(warm.documents()) == {'a', 'b'}
    cold.sync()
    assert cold.documents() == warm.documents()
    put('a', 'revised')
    log.append({'event_id': 'remove-b', 'kind': 'delete', 'id': 'b'})
    put('c', 'third')
    publisher.refresh(log)
    warm.sync()
    cold.sync()
    assert warm.documents() == cold.documents()
    assert set(warm.documents()) == {'a', 'c'}
    assert warm.documents()['a']['body'] == 'revised'
print('compatibility step passed')
