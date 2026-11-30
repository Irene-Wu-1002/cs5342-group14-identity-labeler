# Policy scope and implementation decisions

The measured, sequential version history for presentations is now in
[ITERATION_LOG.md](ITERATION_LOG.md). It retains the original policy names,
imports preserved historical evidence with explicit source-availability limits,
and records future runs using `track_iterations.py`. This file remains the
policy rationale and historical narrative.

Source: Group 14 Assignment 2, sections 1.1–1.2 and 3.2–3.8; Assignment 3,
pages 5–8. The original PDFs are not copied into this repository.

## Implemented policy subset

Similarity creates candidates; it does not establish deception. The prototype
requires an additional presentation signal for `needs_review`. It protects
coincidental shared names, disclosed parody/fan accounts, and pseudonymity.
Non-representative archive/“best of” names plus a fan bio count as a disclosed
alternative identity, consistent with Assignment 2 example 9. Partial disclosure
gets a correction output, not a confirmed-impersonation allegation.

Reference DIDs must be independently curated with provenance. A domain handle,
missing verification badge, or high follower count is neither proof of deception
nor automatic proof of authenticity. No blanket public lookalike labels are emitted.

## Adaptations for Assignment 3

- Batch CSV input replaces production streaming and profile-change events.
- Each post is evaluated with its author's collection-time profile, rather than
  claiming identity intent from a post's text alone.
- Outputs are local review/correction records. Removal, restriction, appeals,
  Ozone integration, and public label publication are outside this baseline.
- The exact reference-name-plus-`official` handle is a baseline presentation
  signal; copied bios require at least 40 normalized characters and 0.95 string
  similarity. Name and handle thresholds are 0.92 and 0.88 respectively, with
  short-string restrictions. These are initial engineering choices, not validated
  policy operating points or calibrated probabilities.
- Disclosure handling is conservative but limited. Common direct negations are
  handled; quotes, long-range negation, multilingual context, and deceptive use
  of fan/parody language need experiments.

## Initial implementation log (2026-11-28)

1. Inspected course starter API and preserved constructor/moderation signatures.
   Added separate explanation records so evaluation can distinguish empty labels,
   missing data, and failures without changing the starter's list return type.
2. Chose snapshots for reproducible offline runs; provided optional public HTTP
   retrieval and disabled silent network fallback in snapshot mode.
3. Separated similarity evidence, corroboration, and final policy decisions.
   Added Person 2's detector protocol and all-target evaluation.
4. Added fictional regression cases, including archive disclosure, an unofficial
   disclaimer, negated parody, a same-name account, and missing author information.

These are implementation decisions, not evidence of empirical performance gains.
Append actual experiments with: version, frozen dataset/split, policy or code
change, observed FP/FN examples, metrics, latency/resources, and why the change
was retained or rejected. Do not invent iterations or fill results before runs.

## Deferred harms and tests

Avatar copying, phishing, role/affiliation reasoning, identity churning,
handle-squatting intent, audience overlap, coordination, evasion and language
fairness remain unimplemented. In particular, a scammer with full parody/fan
disclosure can evade this impersonation baseline. A general scam warning is a
separate decision requiring evidence and tests, not a reason to ignore all
disclosure safeguards.

Assignment 2's impression reductions, appeals, retention, and deployment-time
targets require platform access or a longer pilot. This offline study can measure
classification, review volume, error coverage, and execution resources. It cannot
establish those platform-level outcomes.

## Policy v2 implementation and measured iteration

See [IMPLEMENTATION_V2.md](IMPLEMENTATION_V2.md) for the exact changes, decision
order, source/data fingerprints and the preserved legacy-policy discrepancy.
The unchanged v1 source is archived under `experiments/baseline_v1/`. On the
inspected 156-case synthetic benchmark, decisions matched gold increased from
129 to 156; needs-review recall increased from 33/56 to 56/56, with no newly
observed false positives on that benchmark. The 20 reconstructed development
cases increased from 15 to 20 matches; their match to the team's actual confirmed
list remains pending. These are development results, not unseen-data accuracy.

The v2 loader retains optional metadata, but image/history detection is still
deferred. Full/partial disclosure priority remains unchanged pending an explicit
policy decision on contradictory claims. Original input and gold files remain
unchanged. New, independently annotated validation and final presentation
materials remain team work.

## Follow-up: identity-claim and disclosure signal refinements

The [signal-refinement record](SIGNAL_REFINEMENTS.md) documents three completed
fixes: binding explicitly named official claims to each reference, detecting
supported self-identity/new-account claims, and accepting natural fan-run/parody
account descriptions. Ten new multi-case regression tests were added. The full
suite passes 56 test methods; new paired experiments retain 156/156 benchmark
and 20/20 candidate-calibration matches. These remain development results.

New claim signals do not verify actual identity changes or ownership. Neither
the disclosure/official-claim conflict policy, reference trust model, original
gold data, nor annotation completion status was changed by these fixes.
