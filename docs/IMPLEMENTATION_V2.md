# Policy v2: implementation, evidence and remaining decisions

This is an implementation/iteration record, not the final two-page report.

This document records the original v2 iteration. Subsequent identity-claim and
natural-disclosure fixes, their regression cases and new fingerprinted runs are
documented in [SIGNAL_REFINEMENTS.md](SIGNAL_REFINEMENTS.md). Historical result
folders below are retained as evidence of their original source versions.

## What was implemented

1. Saved the pre-change engine and its imports in `experiments/baseline_v1/source.zip`.
   `manifest.json` fingerprints that source and the original input files. The
   comparison runner verifies the archive before executing it in isolation.
2. Added 20 candidate development cases in `calibration/cases.csv`, selected from
   existing labels: 15 legacy dev cases plus five reviewed benchmark cases.
   Their gold values are copied unchanged. Every case is explicitly pending a
   match to the team's actual confirmed list, which was not found in the files.
   These cases overlap development/benchmark data and are not new validation.
3. Tightened disclosure recognition: account self-presentation at bio clause
   boundaries, or name markers, is required. Hobby descriptions, unrelated
   mentions, common direct negations and quoted phrases do not count.
4. Added explicit edge titles/roles and a finite Cyrillic-lookalike map to
   candidate generation. The original 0.92 name and 0.88 handle thresholds remain.
   Similarity still cannot trigger review alone.
5. Broadened official-account self-description to allow target/role words between
   `official` and `account/page/profile`, while excluding ordinary warning,
   quoted and negated constructions.
6. Empty display names no longer force abstention: a valid DID and handle allow
   evaluation to continue. A missing/blank DID or handle still abstains.
7. Preserved optional avatar hashes, timestamps, follower counts and immutable
   previous-handle sequences through the profile loader. They are available to
   detectors but are not new detection evidence by themselves.
8. Added strict evaluation, paired source-version comparison, fingerprints,
   coverage/error accounting, latency summaries and a separate memory pass.

## Decision order

- Validate input schema; malformed inputs are errors, not safe outcomes.
- Missing DID/handle: `insufficient_data`.
- Reference DID: `allow` (even when display name is empty).
- Compare each target, gathering similarity and corroboration separately.
- No similarity to any target: `allow` within this index's limited scope.
- For each candidate pair: full disclosure -> allow; partial disclosure ->
  disclosure_needed; no disclosure + corroboration -> needs_review; otherwise allow.
- Across pairs, select needs_review > disclosure_needed > allow.

Full/partial disclosure priority was deliberately preserved because the exact
team decision on conflicting disclosures/official claims is not available. The
existing full-parody regression case is retained. No general anti-scam override
or claim of intent detection was introduced.

## Evidence from the same synthetic development benchmark

| Measurement | Frozen v1 | Policy v2 |
|---|---:|---:|
| 156 benchmark decisions matched | 129/156 (82.7%) | 156/156 (100%) |
| needs_review precision | 100% | 100% |
| needs_review end-to-end recall | 58.9% | 100% |
| Candidate calibration decisions matched | 15/20 | 20/20 |
| Original benchmark improvements/regressions | - | 27 / 0 |

These are observed development results, not production or independent held-out
accuracy. The benchmark was already inspected for failure analysis and informed
these improvements. Its examples are synthetic and its class mix is designed.
Passing a case type does not establish use of its named signal: a churn or scam
case can be detected through copied bio rather than history or post semantics.

Machine-readable counts, per-class metrics, errors, per-case changes, resource
methods and source/input hashes are in:

- `experiments/results/benchmark_v2/comparison.json`
- `experiments/results/benchmark_v2/comparison.md`
- `experiments/results/benchmark_v2/case_results.csv`
- `experiments/results/calibration_v2/comparison.json`
- `experiments/results/calibration_v2/comparison.md`
- `experiments/results/calibration_v2/case_results.csv`

Latency is a single offline pass after input loading; it includes explanation
serialization but excludes startup and final output-file writing. Memory uses a
separate subprocess with tracemalloc, including input parsing, inference and
output writing, excluding imports. This is Python-traced memory, not RSS. Both
runs load the full snapshot file even when the selected CSV contains 20 cases.
The first evidence runs overlapped with verification; do not use their timing
numbers as a controlled speed comparison. Prediction counts are unaffected.

## The one deliberately retained legacy-policy mismatch

The dev row `missing_identity` has a valid DID and handle but an empty name.
Its original v1 gold is `insufficient_data`, while the written annotation policy
says an empty name alone is insufficient reason to abstain. V2 therefore returns
`allow` when no candidate evidence is present. The original CSV is unchanged;
current tests explicitly record this policy-version difference and independently
verify that the archived v1 still matches all 16 original dev labels. Reporting
all original dev rows with `evaluate.py --split dev` exposes the mismatch rather
than hiding it. The team's final adjudication of this legacy label is pending.

## Reproduction

Run from the repository root with Python 3.10+; no third-party packages or API
credentials are needed:

```bash
python3 -m unittest discover -s tests -v
python3 run_experiment.py --output-dir experiments/results/new-benchmark-run
python3 run_experiment.py --data calibration/cases.csv --split calibration --output-dir experiments/results/new-calibration-run
python3 evaluate.py --data data.csv --split test --predictions experiments/results/new-benchmark-run/current.jsonl
```

Choose a new output directory on each run: the runner refuses nonempty
folders to preserve prior evidence. It also rejects missing predictions,
duplicate prediction IDs, inconsistent status/labels and changed inputs/source
during a paired run. Each version receives the exact same selected CSV and
snapshot/reference inputs. Gold values never enter the moderation engine.

## Remaining work

- Match or replace the reconstructed candidate list with the team's actual 20
  cases; preserve case reasons and record the approval/adjudication status.
- Resolve contradictory disclosure/official-claim policy with concrete examples.
- Execute independent human annotation and retain filled batches/disagreements.
  The available tools describe a workflow; no completed annotations are claimed.
- Collect or construct previously unused evaluation cases, including languages,
  roles, quotes and legitimate sub-account controls not used for tuning.
- Treat domain ownership, image matching, history detection, handle-squatting
  intent and general scam detection as unimplemented unless separately built
  and tested. `--advanced` remains the existing no-op extension point.
- Complete the two-page PDF, slides and all-member real-time demo video using
  one frozen result version.
