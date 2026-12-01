# Person 2 follow-up: payment request parsing

Two teammate-reported counterexamples were reproduced against the integrated advanced detector: `Send your questions to my account` was classified `needs_review` and `Send $0.01 to this wallet` was classified `allow` for a textually resembling author.

The original payment pattern accepted arbitrary text before a destination. The revised pattern requires an explicit monetary amount (including decimals, supported currency symbols/units and comma grouping) or a bounded financial object (e.g., payment, funds, fee). The request parser opts into decimal-preserving clause splitting; other callers retain the original splitting behavior. Credential detection, quote/warning suppression, identity-candidate requirements, the central disclosure policy and all gold annotations are unchanged. A payment request remains corroborating evidence for review, not proof of fraud.

## Verification

- `python3 -m unittest discover -s tests -q`: 65 test methods passed (previously 64).
- `python3 run_advanced_experiment.py --output-dir outputs/person2_payment_fix`: all 156 original benchmark cases correct in advanced mode, zero execution errors; frozen v1 remains 129/156 and v2 remains 156/156.
- Expanded authored regression suite: 38/38 advanced, 23/38 v2, 36/38 advanced without image, 23/38 advanced without post context, 38/38 advanced without history. The 12 added scenarios include both reported counterexamples, varied payment forms, ordinary nonfinancial requests, warnings, quotes and unrelated authors. The additional parser-level test checks both positive and negative forms independently of the engine.

The original 26-case experiment is historical and remains unchanged. The expanded cases are development regressions, not independent validation; they do not demonstrate a production accuracy gain or comprehensive multilingual/currency coverage. Indirect requests, non-English phrasing, unsupported currency formats, and mixed warning/request messages can still be missed. No live labels were emitted.
