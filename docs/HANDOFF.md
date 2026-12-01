# Integration checklist

## Person 1 — baseline delivery

- [x] Required Python entry point and stable course class signatures.
- [x] CSV input, normalized post/profile records, reference index.
- [x] Offline snapshots, optional live read-only retrieval, no label emission.
- [x] Conservative baseline, explicit decision reasons, all-target comparison.
- [x] Person 2 extension point and regression tests.
- [x] JSONL predictions, per-post timing/request counts, visible errors.
- [x] README, Git ignore rules and CI definition.

## Person 2 — advanced logic

- [ ] Agree on new signals, policy exceptions and available data fields.
- [x] Implement opt-in signals in `advanced.py`; preserve the shared engine.
- [x] Add 26 authored policy regression scenarios and focused signal checks.
- [x] Document paired experiments, ablations, limitations, and unchanged policy/API in `PERSON2_ADVANCED.md`.

## Person 3 — dataset and annotation

- [x] Define review/correction/allowed/unknown annotation criteria before splitting work.
- [ ] Calibrate on shared examples; overlap some annotations and adjudicate disagreements.
- [x] Build approximately 150 diverse post inputs with author/reference context.
- [ ] Preserve provenance/collection time; distinguish real and synthetic samples.
- [x] Avoid sampling only obvious suspects; include matched legitimate controls.
- [x] Freeze tuning/test splits by author DID; avoid near-duplicate leakage.
- [ ] Decide which reviewed input files are submitted and versioned.

## Person 4 — evaluation

- [x] Join ground truth and predictions by exact URL/post_id (`evaluate.py`).
- [x] Separate three decision classes; expose errors/abstentions and metric definitions.
- [x] Report development accuracy, precision, recall and F1 with counts and fingerprints.
- [x] Report failures/insufficient-data coverage separately; do not count them as TN.
- [x] Compare archived v1 and current v2 on the same development inputs.
- [x] Implement/test the opt-in advanced detector; paired results in `experiments/results/person2_advanced/`.
- [ ] Analyze false positives/negatives, including disclosures and shared names.
- [x] Provide offline latency and separate-process Python-traced memory measurements
  with methods, input/source fingerprints and system details.
- [ ] Run controlled/repeated performance or live-API measurements if making those claims.

## Shared final review

- [ ] Fresh checkout can run README commands without untracked dependencies.
- [ ] Submission includes `policy_proposal_labeler.py`, final `data.csv`, supporting
  modules/configuration, documented run/test instructions and group names.
- [ ] Two-page report includes motivation, policy/approach, test design, empirical
  results, FP/FN analysis, implications and next steps.
- [ ] Slides and approximately 10-minute video cover all required topics, an actual
  real-time test demo, ethics, iterations, and every member speaking.
- [ ] Report, slides and video use the same frozen result version.
- [ ] Submit via Gradescope; do not treat a GitHub push as submission.

## Calibration and policy-v2 follow-up

- [x] Preserve original v1 source and unchanged input/gold fingerprints.
- [x] Add behavioral regressions and a reproducible comparison command.
- [ ] Match `calibration/cases.csv` to the actual team-confirmed 20 cases.
- [ ] Adjudicate contradictory disclosure/official claims and the legacy empty-name dev label.
- [ ] Obtain genuinely unused validation cases; the 156-case benchmark informed improvements.
