"""Development regressions for identity claims and natural profile disclosures.

These synthetic probes informed the implementation; they are not an independent
validation set or evidence of completed human adjudication.
"""

from pathlib import Path
import unittest

from identity_labeler.engine import PolicyEngine
from identity_labeler.models import Post, Profile, ReferenceIdentity
from identity_labeler.signals import has_disclosure
from policy_proposal_labeler import AutomatedLabeler


ROOT = Path(__file__).resolve().parents[1]


class SignalRefinementTests(unittest.TestCase):
    def setUp(self):
        self.labeler = AutomatedLabeler(None, ROOT / 'config')

    def decide(self, bio, name='Alex Rivera', handle='alexrivera-fresh.example'):
        return self.labeler.moderate_record(Post(
            'probe', '', Profile('did:plc:refinement', handle, name, bio)))

    def test_official_claim_for_another_entity_does_not_flag_shared_name(self):
        for bio in (
            'Official account for my neighborhood chess club.',
            'Official account of Sam Lee.',
            'Official neighborhood chess club account.',
            'Official Alex Rivera Chess Club account.',
            "Official account of Alex Rivera's chess club.",
            'Official account for my chess club. I admire Alex Rivera.',
        ):
            with self.subTest(bio=bio):
                self.assertEqual(self.decide(bio).decision, 'allow')

    def test_official_claim_can_still_identify_the_target(self):
        for bio in (
            'Official account of Alex Rivera.',
            'Official account for Alex Rivera.',
            'This is the official Alex Rivera support account.',
            'Official support account for Alex Rivera.',
            'Official account of Dr. Alex Rivera.',
        ):
            with self.subTest(bio=bio):
                result = self.decide(bio)
                self.assertEqual(result.decision, 'needs_review')
                self.assertIn('official_claim', self.signal_codes(result))

    def test_generic_official_claim_still_needs_a_candidate(self):
        for bio in ('Official account.', 'Our official support account.',
                    'This is the official account.'):
            with self.subTest(bio=bio):
                self.assertEqual(self.decide(bio).decision, 'needs_review')
                self.assertEqual(self.decide(bio, name='Casey Jones',
                                            handle='caseyjones.example').decision, 'allow')

    def test_official_claim_is_bound_to_each_reference_separately(self):
        references = [ReferenceIdentity(Profile('did:plc:' + key, handle, name, ''), 'fictional')
                      for key, handle, name in (
                          ('alex', 'alexrivera.example', 'Alex Rivera'),
                          ('sam', 'samlee.example', 'Sam Lee'))]
        engine = PolicyEngine(references)
        result = engine.evaluate(Post('probe', '', Profile(
            'did:plc:other', 'samlee.example', 'Alex Rivera', 'Official account of Sam Lee.')))
        decisions = {pair.target_did: pair.decision for pair in result.pairs}
        self.assertEqual(decisions, {'did:plc:alex': 'allow', 'did:plc:sam': 'needs_review'})

    def test_self_identity_and_new_account_claims_support_review(self):
        for bio in (
            'This is the real Alex Rivera. Follow my new account.',
            "I'm the real Alex Rivera.",
            'I am Alex Rivera.',
            'Alex Rivera here. Community updates.',
            "This is Alex Rivera's new account.",
            'This is my new account.',
            'Our new account. Please follow us here.',
            'We moved to this account.',
            "We've moved to this account.",
            'My previous account was hacked. This is my new account.',
        ):
            with self.subTest(bio=bio):
                result = self.decide(bio)
                self.assertEqual(result.decision, 'needs_review')
                self.assertTrue({'self_identity_claim', 'new_account_claim'} & self.signal_codes(result))

    def test_new_identity_signals_cannot_flag_an_unrelated_author(self):
        for bio in ('This is my new account.', 'We moved to this account.',
                    'This is the real Alex Rivera.'):
            with self.subTest(bio=bio):
                self.assertEqual(self.decide(bio, name='Casey Jones',
                                            handle='caseyjones.example').decision, 'allow')

    def test_claims_about_others_quotes_and_negations_do_not_trigger_review(self):
        for bio in (
            'Not the real Alex Rivera.',
            'I am not Alex Rivera.',
            'This is not my new account.',
            "This isn't my new account.",
            'My new account is not this one.',
            '"This is the real Alex Rivera."',
            '“This is my new account.”',
            'Watch out for fake accounts saying this is the real Alex Rivera.',
            'The real Alex Rivera has a new account.',
            "Follow Alex Rivera's new account.",
            'Alex Rivera moved to a new account.',
            "We haven't moved to this account.",
            'We moved to a new apartment.',
            'This is the real Sam Lee.',
            'I am Sam Lee.',
            "This is Sam Lee's new account.",
            'This is my new account for my neighborhood chess club.',
            'Official account of Sam Lee.',
        ):
            with self.subTest(bio=bio):
                self.assertEqual(self.decide(bio).decision, 'allow')

    def test_natural_disclosure_is_recognized_in_the_bio(self):
        for bio in (
            'An account run by fans of Alex Rivera. Not affiliated.',
            'A page managed by fans of Alex Rivera.',
            'This account is run by fans of Alex Rivera.',
            'This is an account managed by fans.',
            'We are fans running this account.',
            'A fan-run account for Alex Rivera.',
            'This is a fan run page for Alex Rivera.',
            'This account is a parody of Alex Rivera.',
            'This account is an unofficial parody account.',
            'An unofficial parody account for Alex Rivera.',
        ):
            with self.subTest(bio=bio):
                self.assertTrue(has_disclosure(bio))
                self.assertEqual(self.decide(bio, name='Alex Rivera (Fan)').decision, 'allow')
                self.assertEqual(self.decide(bio).decision, 'disclosure_needed')

    def test_discussion_quotes_and_negated_disclosures_are_not_disclosures(self):
        for bio in (
            'This account is not run by fans.',
            "This account isn't a parody account.",
            'This account is not a parody account.',
            'This account discusses fan-run accounts.',
            'An account warning about parody accounts.',
            'I write about accounts run by fans.',
            'We are not fans running this account.',
            'My chess club is run by fans of Alex Rivera.',
            '"An account run by fans of Alex Rivera."',
        ):
            with self.subTest(bio=bio):
                self.assertFalse(has_disclosure(bio))
                self.assertEqual(self.decide('Official account. ' + bio).decision, 'needs_review')

    def test_new_claims_preserve_existing_disclosure_priority(self):
        bio = 'Parody account. This is the real Alex Rivera. This is my new account.'
        self.assertEqual(self.decide(bio, name='Alex Rivera (Parody)').decision, 'allow')
        self.assertEqual(self.decide(bio).decision, 'disclosure_needed')

    @staticmethod
    def signal_codes(result):
        return {signal.code for pair in result.pairs for signal in pair.signals}


if __name__ == '__main__':
    unittest.main()
