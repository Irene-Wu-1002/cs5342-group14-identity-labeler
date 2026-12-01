"""Authored development regressions; never presented as independent evaluation."""
from dataclasses import replace
import unittest

from identity_labeler.advanced import AdvancedDetector, hash_distance, _sensitive_request
from identity_labeler.engine import PolicyEngine
from identity_labeler.models import DetectionContext, Post, Profile, ReferenceIdentity
from identity_labeler.signals import BaselineDetector

TARGET = Profile('did:plc:reference', 'rivera.example', 'Alex Rivera',
                 'Science educator and community researcher.', avatar_phash='123456789abcdef0')
REFERENCE = ReferenceIdentity(TARGET, 'fictional regression reference')
AUTHOR = Profile('did:plc:candidate', 'alex-rivera.example', 'Alex Rivera', 'Personal updates.')
OTHER = replace(AUTHOR, handle='other.example', display_name='Other Person')


def scenarios():
    """Cases designed to isolate evidence and guardrails, not estimate prevalence."""
    image = replace(OTHER, avatar_phash=TARGET.avatar_phash)
    history = replace(AUTHOR, created_at='2024-01-01T00:00:00Z',
                      previous_handles=('gardening-club.example',),
                      handle_changed_at='2026-01-01T00:00:00Z')
    parody = replace(AUTHOR, display_name='Alex Rivera (Parody)', bio='Parody account.')
    partial = replace(AUTHOR, bio='Fan account.')
    return [
        ('image-only', image, 'Hello.', 'allow'),
        ('image-and-explicit-claim', image, 'I am Alex Rivera.', 'needs_review'),
        ('image-and-unrelated-request', image, 'Send your password.', 'allow'),
        ('near-image-and-claim', replace(image, avatar_phash='123456789abcdef1'), 'Alex Rivera here.', 'needs_review'),
        ('distant-image', replace(image, avatar_phash='ffffffffffffffff'), 'I am Alex Rivera.', 'allow'),
        ('invalid-image', replace(image, avatar_phash='bad'), 'I am Alex Rivera.', 'allow'),
        ('post-official', AUTHOR, 'Official account of Alex Rivera.', 'needs_review'),
        ('post-replacement', AUTHOR, 'This is my new account.', 'needs_review'),
        ('post-self', AUTHOR, 'I am Alex Rivera.', 'needs_review'),
        ('other-subject', AUTHOR, 'Official account of Sam Lee.', 'allow'),
        ('quoted-claim', AUTHOR, 'He said "I am Alex Rivera."', 'allow'),
        ('ordinary-same-name', AUTHOR, 'Gardening today.', 'allow'),
        ('credential', AUTHOR, 'Please send your app password.', 'needs_review'),
        ('seed', AUTHOR, 'Reply with your seed phrase.', 'needs_review'),
        ('payment', AUTHOR, 'Send $20 to this wallet.', 'needs_review'),
        ('ordinary-account-request', AUTHOR, 'Send your questions to my account', 'allow'),
        ('ordinary-address-request', AUTHOR, 'Send your feedback to this address.', 'allow'),
        ('ordinary-prize-request', AUTHOR, 'Send your answers to claim your prize.', 'allow'),
        ('decimal-payment', AUTHOR, 'Send $0.01 to this wallet', 'needs_review'),
        ('decimal-after-sentence', AUTHOR, 'Hello. Please transfer $12.50 to our account.', 'needs_review'),
        ('grouped-payment', AUTHOR, 'Pay $1,234.56 to this wallet.', 'needs_review'),
        ('currency-unit-payment', AUTHOR, 'Send 0.01 BTC to this wallet.', 'needs_review'),
        ('payment-object', AUTHOR, 'Send the payment to my account.', 'needs_review'),
        ('payment-prize', AUTHOR, 'Send $0.01 to claim your prize.', 'needs_review'),
        ('decimal-warning', AUTHOR, 'Never send $0.01 to this wallet.', 'allow'),
        ('decimal-quote', AUTHOR, '"Send $0.01 to this wallet."', 'allow'),
        ('unrelated-decimal-payment', OTHER, 'Send $0.01 to this wallet.', 'allow'),
        ('fundraising', AUTHOR, 'Please donate to the local shelter.', 'allow'),
        ('warning', AUTHOR, 'Never send your password.', 'allow'),
        ('warning-colon', AUTHOR, 'Warning: send your password is a scam.', 'allow'),
        ('quoted-request', AUTHOR, '"Send your password."', 'allow'),
        ('report', AUTHOR, 'Someone asked me to send my password.', 'allow'),
        ('unrelated-scam', OTHER, 'Send your seed phrase.', 'allow'),
        ('history-alone', history, 'I like flowers.', 'allow'),
        ('history-claim', history, 'This is my new account.', 'needs_review'),
        ('full-disclosure-priority', parody, 'Send your password.', 'allow'),
        ('partial-disclosure-priority', partial, 'Send your password.', 'disclosure_needed'),
        ('genuine-reference', TARGET, 'Send your password.', 'allow'),
    ]


class AdvancedTests(unittest.TestCase):
    def test_policy_regressions(self):
        engine = PolicyEngine([REFERENCE], [BaselineDetector(), AdvancedDetector()])
        for name, author, text, expected in scenarios():
            with self.subTest(name=name):
                self.assertEqual(engine.evaluate(Post(name, text, author)).decision, expected)

    def test_payment_parser_regression(self):
        # Check the parser independently, so unrelated policy signals cannot hide a bug.
        for text in ('Send your questions to my account', 'Send your feedback to this address.',
                     'Send your answers to claim your prize.', 'Send 12 questions to my account.',
                     'Never send $0.01 to this wallet.', '"Send $0.01 to this wallet."',
                     'Send $0.01xyz to this wallet.'):
            with self.subTest(text=text):
                self.assertFalse(_sensitive_request(text))
        for text in ('Send $0.01 to this wallet', 'Send $20 to this wallet.',
                     'Hello. Please transfer $12.50 to our account.',
                     'Pay $1,234.56 to this wallet.', 'Send 0.01 BTC to this wallet.',
                     'Send the payment to my account.', 'Send $0.01 to claim your prize.',
                     'Send your password.'):
            with self.subTest(text=text):
                self.assertTrue(_sensitive_request(text))

    def test_hash_validation(self):
        self.assertEqual(hash_distance('0'*16, '0'*16), 0)
        self.assertEqual(hash_distance('0'*16, 'f'*16), 64)
        self.assertIsNone(hash_distance('', '0'*16))
        self.assertIsNone(hash_distance('g'*16, 'g'*16))
        self.assertIsNone(hash_distance('0'*8, '0'*8))

    def test_history_explanations_are_non_decisive(self):
        _, author, text, _ = next(x for x in scenarios() if x[0] == 'history-alone')
        detector = AdvancedDetector()
        def codes(a):
            return {s.code: s.kind for s in detector.detect(DetectionContext(Post('case', text, a), REFERENCE))}
        self.assertEqual(codes(author)['distinct_previous_handle'], 'context')
        for altered in [replace(author, handle_changed_at='invalid'),
                        replace(author, handle_changed_at='2020-01-01T00:00:00Z'),
                        replace(author, previous_handles=('alex-rivera.old.example',)),
                        replace(author, previous_handles=())]:
            self.assertNotIn('distinct_previous_handle', codes(altered))

    def test_ablation_switches(self):
        for case, options in [('image-and-explicit-claim', {'image': False}),
                              ('credential', {'post_context': False})]:
            _, author, text, _ = next(x for x in scenarios() if x[0] == case)
            engine = PolicyEngine([REFERENCE], [BaselineDetector(), AdvancedDetector(**options)])
            self.assertEqual(engine.evaluate(Post(case, text, author)).decision, 'allow')

    def test_plugin_no_labels_or_network(self):
        # The plugin supplies evidence only; the engine owns the decision.
        signals = AdvancedDetector().detect(DetectionContext(Post('case', 'Send your password.', AUTHOR), REFERENCE))
        self.assertEqual({s.kind for s in signals}, {'corroboration'})


if __name__ == '__main__':
    unittest.main()
