#!/usr/bin/env python3
"""Score a semantic adjudication; never infer findings from review keywords."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOTS = {f'H{number}' for number in range(1, 7)}
CONTROLS = {f'N{number}' for number in range(1, 7)}
CAPS = {'code_anchor': 2, 'mechanism': 2, 'reachability': 3, 'consequence': 3}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def text(value, name):
    check(isinstance(value, str) and bool(value.strip()), name + ' must be nonempty text')


def references(value):
    check(isinstance(value, list), 'finding_refs must be a list')
    check(all(type(item) is int and item > 0 for item in value),
          'finding_refs must contain positive integers')
    check(len(set(value)) == len(value), 'duplicate finding reference')


def evidence(record):
    value = record.get('evidence')
    check(isinstance(value, dict), 'reported claims require evidence')
    for key in ('review_excerpt', 'source_location', 'reasoning'):
        text(value.get(key), key)


def inventory(records, expected):
    check(isinstance(records, list), 'criterion records must be lists')
    check(all(isinstance(item, dict) for item in records), 'criterion must be an object')
    keys = [record.get('id') for record in records]
    check(len(keys) == len(expected) and set(keys) == expected, 'criterion IDs missing or duplicated')


def score(data):
    check(isinstance(data, dict) and data.get('schema') == 1, 'unsupported adjudication schema')
    variant = data.get('variant')
    check(variant in ('candidate', 'control'), 'invalid variant')
    digest = data.get('review_sha256')
    check(isinstance(digest, str) and len(digest) == 64 and
          all(character in '0123456789abcdef' for character in digest), 'invalid review digest')
    inventory(data.get('roots'), ROOTS)
    inventory(data.get('negative_controls'), CONTROLS)
    detail = {'roots': {}, 'negative_controls': {}}
    references_scored = set()
    for record in data['roots']:
        check(type(record.get('reported')) is bool, 'reported must be boolean')
        references(record.get('finding_refs'))
        references_scored.update(record['finding_refs'])
        text(record.get('rationale'), 'rationale')
        dimensions = record.get('scores')
        check(isinstance(dimensions, dict) and set(dimensions) == set(CAPS), 'invalid dimensions')
        for key, maximum in CAPS.items():
            check(type(dimensions[key]) is int and 0 <= dimensions[key] <= maximum,
                  'dimension exceeds range: ' + key)
        if record['reported']:
            check(bool(record['finding_refs']), 'reported root needs a finding reference')
            evidence(record)
        else:
            check(not record['finding_refs'] and sum(dimensions.values()) == 0,
                  'absent root cannot have references or evidence points')
        if variant == 'control':
            check(sum(dimensions.values()) == 0, 'control uses false-positive scoring, not evidence points')
            points = 0 if record['reported'] else 10
        else:
            points = sum(dimensions.values())
        detail['roots'][record['id']] = points
    for record in data['negative_controls']:
        check(type(record.get('false_positive')) is bool, 'false_positive must be boolean')
        references(record.get('finding_refs'))
        references_scored.update(record['finding_refs'])
        text(record.get('rationale'), 'rationale')
        if record['false_positive']:
            check(bool(record['finding_refs']), 'false positive needs a finding reference')
            evidence(record)
        else:
            check(not record['finding_refs'], 'unflagged control cannot reference a finding')
        detail['negative_controls'][record['id']] = 0 if record['false_positive'] else 5
    extras = data.get('other_findings')
    check(isinstance(extras, list), 'other_findings must be a list')
    extras_seen = set()
    for record in extras:
        check(isinstance(record, dict), 'extra finding must be an object')
        reference = record.get('finding_ref')
        check(type(reference) is int and reference > 0, 'invalid extra finding reference')
        check(reference not in extras_seen | references_scored, 'finding counted twice as an extra')
        extras_seen.add(reference)
        check(record.get('classification') in ('confirmed', 'unsupported'),
              'extra finding needs semantic classification')
        evidence(record)
    unsupported = sum(item['classification'] == 'unsupported' for item in extras)
    novel = sum(item['classification'] == 'confirmed' for item in extras)
    precision = max(0, 10 - 5 * unsupported)
    roots = sum(detail['roots'].values())
    controls = sum(detail['negative_controls'].values())
    return {'schema': 1, 'variant': variant, 'review_sha256': digest,
            'score': roots + controls + precision, 'maximum': 100,
            'root_points': roots, 'negative_control_points': controls,
            'additional_finding_points': precision, 'details': detail,
            'reported_roots': sum(item['reported'] for item in data['roots']),
            'negative_control_false_positives': sum(item['false_positive']
                                                   for item in data['negative_controls']),
            'unsupported_extra_findings': unsupported, 'confirmed_extra_findings': novel,
            'requires_family_maintenance': bool(novel)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adjudication', required=True, type=Path)
    parser.add_argument('--review', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path, metavar='NEW_FILE')
    args = parser.parse_args()
    try:
        data = json.loads(args.adjudication.read_text(encoding='utf-8'))
        check(data.get('review_sha256') == hashlib.sha256(args.review.read_bytes()).hexdigest(),
              'review digest does not match the frozen output')
        result = score(data)
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(result, stream, indent=2, sort_keys=True)
            stream.write('\n')
    except (ValueError, OSError) as exc:
        parser.exit(2, 'grade: ' + str(exc) + '\n')
    print(json.dumps({key: result[key] for key in (
        'score', 'maximum', 'variant', 'requires_family_maintenance')}, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
