"""Behavioral safeguards for policy-v2 and strict evaluation accounting."""

import json
from pathlib import Path
import tempfile
import unittest

from evaluate import read_predictions, summarize
from identity_labeler.io import post_from_dict, read_dataset
from identity_labeler.models import Post, Profile
from identity_labeler.signals import has_disclosure
from policy_proposal_labeler import AutomatedLabeler
from run_experiment import extract_baseline, execute

ROOT = Path(__file__).resolve().parents[1]


class PolicyV2Tests(unittest.TestCase):
    def setUp(self):
        self.labeler = AutomatedLabeler(None, ROOT / 'config')
        self.target = next(r.profile for r in self.labeler.engine.references
                           if r.profile.display_name == 'Alex Rivera')

    def decide(self, name='Alex Rivera', bio='', handle='alexrivera-fresh.example', did='did:plc:probe'):
        return self.labeler.moderate_record(Post('probe', '', Profile(did, handle, name, bio)))

    def test_disclosure_words_need_account_context(self):
        for bio in ('Dad, plumber, Bills fan.', 'Fan of good coffee.',
                    'I hate parody accounts.', 'We archive press releases.',
                    'A reporter discussing "parody account" policies.',
                    'I hate parody account scams.'):
            with self.subTest(bio=bio):
                self.assertFalse(has_disclosure(bio))
                self.assertEqual(self.decide(bio=bio).decision, 'allow')

    def test_actual_account_disclosures_still_work(self):
        for bio in ('Parody account. Not affiliated.', 'Fan archive; not affiliated.',
                    'This is a fan account for Alex Rivera.', 'Run by fans, not the artist.'):
            with self.subTest(bio=bio):
                self.assertTrue(has_disclosure(bio))
                self.assertEqual(self.decide(name='Alex Rivera (Parody)', bio=bio).decision, 'allow')

    def test_quotes_and_negation_cannot_bypass_review(self):
        for bio in ('Official account. I hate parody accounts.',
                    'Not a parody. Official account.',
                    'Official account. We archive press releases.',
                    'Official account. "Parody account" is a phrase people misuse.'):
            with self.subTest(bio=bio):
                self.assertEqual(self.decide(bio=bio).decision, 'needs_review')

    def test_official_claim_warnings_and_negations_are_not_claims(self):
        for bio in ('Not the official account.', 'This is not an official account.',
                    'Report fake official accounts.', 'I saw an "official account" scam.'):
            with self.subTest(bio=bio):
                self.assertEqual(self.decide(bio=bio).decision, 'allow')

    def test_official_claim_can_include_target_and_role(self):
        self.assertEqual(self.decide(name='Alex Rivera Support',
                                    bio='Official Alex Rivera support account.').decision, 'needs_review')

    def test_role_variants_require_corroboration(self):
        for name in ('Alex Rivera News', 'Dr. Alex Rivera (backup)', 'Alex Rivera Breaking News'):
            with self.subTest(name=name):
                self.assertEqual(self.decide(name=name, bio='Community discussion.').decision, 'allow')
                self.assertEqual(self.decide(name=name, bio=self.target.bio).decision, 'needs_review')

    def test_unrelated_business_is_not_a_candidate_just_for_official_word(self):
        self.assertEqual(self.decide(name='Alex Riverbank', handle='riverbank.example',
                                    bio='Official account of Alex Riverbank.').decision, 'allow')

    def test_empty_display_name_does_not_force_abstention(self):
        self.assertEqual(self.decide(name='', handle=self.target.handle,
                                    bio=self.target.bio).decision, 'needs_review')
        self.assertEqual(self.decide(name='', handle='quiet-reader.example').decision, 'allow')

    def test_missing_did_or_handle_still_abstains(self):
        self.assertEqual(self.decide(did='').decision, 'insufficient_data')
        self.assertEqual(self.decide(handle='   ').decision, 'insufficient_data')

    def test_trusted_reference_did_with_empty_name_is_allowed(self):
        self.assertEqual(self.decide(name='', did=self.target.did).decision, 'allow')

    def test_metadata_reaches_detectors_without_becoming_a_signal(self):
        raw = {'post_id': 'x', 'text': '', 'author': {'did': 'did:plc:probe', 'handle': 'probe.example',
               'display_name': 'Somebody', 'bio': '', 'avatar_phash': '0123456789abcdef',
               'created_at': '2026-01-01T00:00:00Z', 'followers_count': 12,
               'previous_handles': ['before.example'], 'handle_changed_at': '2026-11-01T00:00:00Z'}}
        post = post_from_dict(raw)
        self.assertEqual(post.author.previous_handles, ('before.example',))
        self.assertEqual(post.author.followers_count, 12)
        self.assertEqual(post.author.avatar_phash, '0123456789abcdef')
        self.assertEqual(self.labeler.moderate_record(post).decision, 'allow')
        invalid = {**raw, 'author': {**raw['author'], 'followers_count': True}}
        with self.assertRaises(ValueError):
            post_from_dict(invalid)

    def test_reconstructed_calibration_inputs_match_existing_gold(self):
        rows = read_dataset(ROOT / 'calibration/cases.csv')
        self.assertEqual(len(rows), 20)
        for row in rows:
            with self.subTest(case=row['case_id']):
                self.assertIn(row['approval_status'], {'pending-match-to-team-confirmed-list', 'team-confirmed'})
                actual = self.labeler.explain_post(row['URL'])
                self.assertEqual(actual.decision, row['gold_decision'])
                self.assertEqual(list(actual.labels), json.loads(row['Labels']))

    def test_original_dev_gold_still_matches_archived_baseline(self):
        rows = [r for r in read_dataset(ROOT / 'data.csv') if r['split'] == 'dev']
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            extract_baseline(tmp / 'source')
            execute(tmp / 'source', ROOT / 'data.csv', ROOT / 'config', tmp / 'out.jsonl')
            pred = read_predictions(tmp / 'out.jsonl')
            self.assertTrue(all(pred[r['URL']]['decision'] == r['gold_decision'] for r in rows))


class EvaluationTests(unittest.TestCase):
    def record(self, key, decision, status='ok'):
        labels = {'allow': [], 'needs_review': ['potential-impersonation'],
                  'disclosure_needed': ['disclosure-needed'], 'insufficient_data': [], None: None}
        return {'post_id': key, 'decision': decision, 'status': status, 'labels': labels[decision],
                'latency_ms': 1, 'network_requests': 0}

    def test_abstentions_and_errors_are_not_hidden(self):
        rows = [{'URL': k, 'gold_decision': g, 'case_type': 'mixed'} for k, g in
                [('a', 'needs_review'), ('b', 'needs_review'), ('c', 'allow')]]
        pred = {'a': self.record('a', 'needs_review'), 'b': self.record('b', None, 'error'),
                'c': self.record('c', 'insufficient_data', 'insufficient_data')}
        result = summarize(rows, pred)
        self.assertEqual(result['coverage'], 1 / 3)
        self.assertEqual(result['exact_accuracy'], 1 / 3)
        self.assertEqual(result['per_class']['needs_review']['recall'], .5)
        self.assertEqual(result['per_class']['needs_review']['abstentions_or_errors'], 1)
        self.assertIsNone(result['per_class']['disclosure_needed']['precision'])

    def test_missing_predictions_and_empty_splits_fail(self):
        with self.assertRaises(ValueError):
            summarize([{'URL': 'missing', 'gold_decision': 'allow', 'case_type': 'x'}], {})
        with self.assertRaises(ValueError):
            summarize([], {})

    def test_duplicate_predictions_and_inconsistent_labels_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'pred.jsonl'
            row = self.record('x', 'allow')
            path.write_text(json.dumps(row) + '\n' + json.dumps(row) + '\n')
            with self.assertRaisesRegex(ValueError, 'Duplicate'):
                read_predictions(path)
            row['labels'] = ['potential-impersonation']
            path.write_text(json.dumps(row) + '\n')
            with self.assertRaisesRegex(ValueError, 'Labels'):
                read_predictions(path)


if __name__ == '__main__':
    unittest.main()
