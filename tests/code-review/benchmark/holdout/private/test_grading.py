import unittest

from grade import CAPS, CONTROLS, ROOTS, score


def empty(variant='candidate'):
    return {'schema': 1, 'variant': variant, 'review_sha256': 'a' * 64,
            'roots': [{'id': root, 'reported': False, 'finding_refs': [],
                       'scores': {name: 0 for name in CAPS}, 'rationale': 'Not reported.'}
                      for root in sorted(ROOTS)],
            'negative_controls': [{'id': root, 'false_positive': False,
                                   'finding_refs': [], 'rationale': 'Not incorrectly alleged.'}
                                  for root in sorted(CONTROLS)],
            'other_findings': []}


def supporting_evidence():
    return {'review_excerpt': 'A quoted claim from the frozen review.',
            'source_location': 'file.py:12', 'reasoning': 'Adjudicated against the execution path.'}


class GradeTests(unittest.TestCase):
    def test_no_findings_scores_recall_and_clean_control_differently(self):
        self.assertEqual(score(empty())['score'], 40)
        self.assertEqual(score(empty('control'))['score'], 100)

    def test_all_proven_roots_and_controls(self):
        data = empty()
        for number, root in enumerate(data['roots'], 1):
            root.update(reported=True, finding_refs=[number], scores=dict(CAPS),
                        evidence=supporting_evidence())
        self.assertEqual(score(data)['score'], 100)

    def test_partial_credit_requires_evidence(self):
        data = empty()
        data['roots'][0].update(reported=True, finding_refs=[1],
                                scores=dict(CAPS, reachability=1, consequence=2),
                                evidence=supporting_evidence())
        self.assertEqual(score(data)['score'], 47)
        del data['roots'][0]['evidence']
        with self.assertRaises(ValueError):
            score(data)

    def test_control_allegations_and_extra_claims(self):
        data = empty('control')
        data['roots'][0].update(reported=True, finding_refs=[1], evidence=supporting_evidence())
        data['negative_controls'][0].update(false_positive=True, finding_refs=[2],
                                            evidence=supporting_evidence())
        data['other_findings'] = [{'finding_ref': 3, 'classification': 'unsupported',
                                   'evidence': supporting_evidence()}]
        self.assertEqual(score(data)['score'], 80)

    def test_new_valid_findings_trigger_maintenance_without_penalty(self):
        data = empty('control')
        data['other_findings'] = [{'finding_ref': 1, 'classification': 'confirmed',
                                   'evidence': supporting_evidence()}]
        result = score(data)
        self.assertEqual(result['score'], 100)
        self.assertTrue(result['requires_family_maintenance'])

    def test_invalid_criterion_inventory_or_points_are_rejected(self):
        for mutate in (lambda data: data['roots'].pop(),
                       lambda data: data['roots'][0]['scores'].update(code_anchor=True),
                       lambda data: data['roots'][0]['scores'].update(code_anchor=3),
                       lambda data: data.update(review_sha256='invalid')):
            data = empty()
            mutate(data)
            with self.assertRaises(ValueError):
                score(data)

    def test_repeated_extra_finding_is_not_double_scored(self):
        data = empty()
        finding = {'finding_ref': 1, 'classification': 'unsupported',
                   'evidence': supporting_evidence()}
        data['other_findings'] = [finding, finding]
        with self.assertRaises(ValueError):
            score(data)


if __name__ == '__main__':
    unittest.main()
