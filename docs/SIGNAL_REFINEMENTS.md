# Identity-claim and disclosure signal refinements

This follow-up to [policy v2](IMPLEMENTATION_V2.md) implements three fixes found
during code review. It changes evidence extraction in `identity_labeler/signals.py`,
not the centralized decision order or the two label strings.

## 1. Official claims must refer to the candidate identity

Previously a person named Alex Rivera with bio `Official account for my
neighborhood chess club.` was flagged because any recognized official claim
corroborated a similar name. The claim did not actually identify the reference.

The detector now evaluates each author/reference pair separately:

- Explicit subjects after `of`, `for`, `by`, `belonging to`, or `representing`
  must match normalized reference-name forms.
- Qualifiers before `account/page/profile` must be supported generic roles
  (such as support or safety) or match the reference-name forms. A separate
  chess club is not accepted merely because its name contains the reference.
- Bare self-descriptions such as `Official account.` remain corroboration when
  a name/handle candidate exists, preserving the existing conservative review
  policy. This is not identity verification.
- Quoted speech and common direct negations/warnings remain excluded in the
  tested patterns. An unrelated claim in one sentence is not bound to a target
  merely mentioned in another sentence.

For example, `Official account of Sam Lee` cannot corroborate impersonation of
Alex Rivera. If a profile resembles both references, that evidence applies only
to Sam Lee. Matching is bounded English/name normalization, not general entity
resolution, affiliation reasoning, or proof of authorization.

## 2. Explicit self-identity and new-account claims

Two explanatory corroboration codes are now available:

| Code | Supported examples | Boundaries |
|---|---|---|
| `self_identity_claim` | `This is the real Alex Rivera.`, `I am Alex Rivera.`, `Alex Rivera here.` | The named subject must match the current reference. |
| `new_account_claim` | `This is my new account.`, `Our new account.`, `We moved to this account.`, `This is Alex Rivera's new account.` | Requires supported self-description; explicit named subjects must match the reference. |

An existing name/handle candidate is still required. A normal unrelated author
does not receive a review label merely for opening a new account. Third-person
discussion (`The real Alex Rivera has a new account`), quotations, common direct
negations, and moving to a new apartment do not count in the tested patterns.

These are **bio claims**, not observed rename history, identity continuity,
intent, or actual account migration. Longer or unfamiliar wording can still be
missed. Bare new-account claims can still flag legitimate same-name authors;
the output requests review rather than asserting confirmed impersonation.

## 3. Natural fan/parody account descriptions

The bio parser now accepts explicit account self-descriptions including:

- `An account run by fans of Alex Rivera. Not affiliated.`
- `This account is run by fans of Alex Rivera.`
- `This is an account managed by fans.`
- `We are fans running this account.`
- `A fan-run account for Alex Rivera.`
- `This account is a parody of Alex Rivera.`

For a resembling author, recognized bio disclosure plus a display-name marker
such as `Alex Rivera (Fan)` yields `allow`; bio-only disclosure still yields
`disclosure_needed`. Hobby mentions, descriptions of other accounts, quotes,
and common direct negations remain negative controls.

## Observed examples

All names and profiles in these development regressions are fictional. Each
example assumes a valid, non-reference author resembling indexed Alex Rivera.

| Bio / display-name context | Before refinements | After refinements |
|---|---|---|
| `Official account for my neighborhood chess club.` | `needs_review` | `allow` |
| `Official account of Sam Lee.` | `needs_review` | `allow` |
| `This is the real Alex Rivera. Follow my new account.` | `allow` | `needs_review` |
| `Our new account. Please follow us here.` | `allow` | `needs_review` |
| Name `Alex Rivera (Fan)`; bio `An account run by fans of Alex Rivera. Not affiliated.` | `disclosure_needed` | `allow` |

## Verification and reproduction

The new `tests/test_signal_refinements.py` adds 10 test methods with multiple
positive and negative cases, including per-reference attribution, quote/negation
controls, unrelated-author controls, and the preserved disclosure priority.
The suite passes **56 test methods**. These examples informed the fixes and
are regression/development evidence, not independent validation or human
adjudication.

The unchanged 156-case development benchmark still matches **156/156** and
the overlapping candidate calibration still matches **20/20**. Fresh paired
frozen-v1/current results, source/input fingerprints, error accounting and
resource measurements are saved separately from the original v2 evidence:

- [Benchmark comparison](../experiments/results/benchmark_signal_refinements/comparison.md)
- [Candidate calibration comparison](../experiments/results/calibration_signal_refinements/comparison.md)

```bash
python3 -m unittest discover -s tests -v
python3 run_experiment.py --output-dir experiments/results/new-signal-benchmark
python3 run_experiment.py --data calibration/cases.csv --split calibration --output-dir experiments/results/new-signal-calibration
```

Use new output directories. The runner compares frozen v1 with the current
implementation, not the immediately preceding v2 implementation. The original
v2 results remain in `benchmark_v2/` and `calibration_v2/` with their own source
fingerprints. Identical benchmark answers do not imply identical explanations;
the new signals may add evidence without changing a decision.

## Unchanged decisions and remaining work

- Full/partial disclosure retains its existing priority over corroboration,
  including contradictory official/self-identity claims. Team adjudication of
  that policy remains pending.
- The original gold/snapshots/reference index are unchanged. The legacy dev
  `missing_identity` discrepancy and candidate calibration approval status remain.
- Trusted sub-account relationships, avatar matching, actual history detection,
  general scam detection and domain ownership verification were not added.
- Completed human annotation, new independent validation and final course
  reporting/presentation materials remain separate work.
