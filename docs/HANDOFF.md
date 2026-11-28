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
- [ ] Implement real signals in `advanced.py`; the current module is a no-op.
- [ ] Add tricky legitimate examples and adversarial false-negative cases.
- [ ] Document actual experiments and policy changes; preserve shared API.

## Person 3 — dataset and annotation

- [ ] Define review/correction/allowed/unknown annotation criteria before splitting work.
- [ ] Calibrate on shared examples; overlap some annotations and adjudicate disagreements.
- [ ] Build approximately 150 diverse post inputs with author/reference context.
- [ ] Preserve provenance/collection time; distinguish real and synthetic samples.
- [ ] Avoid sampling only obvious suspects; include matched legitimate controls.
- [ ] Freeze tuning/test splits by author DID; avoid near-duplicate leakage.
- [ ] Decide which reviewed input files are submitted and versioned.

## Person 4 — evaluation

- [ ] Join ground truth and predictions by exact URL/post_id.
- [ ] Define whether each output category is separate or how it maps to a binary task.
- [ ] Report accuracy, precision, recall and F1 as applicable, with counts.
- [ ] Report failures/insufficient-data coverage separately; do not count them as TN.
- [ ] Compare baseline and advanced on the same frozen test set.
- [ ] Analyze false positives/negatives, including disclosures and shared names.
- [ ] Benchmark cached local inference separately from live API retrieval; measure
  memory with a stated method and report sample sizes/hardware/cache conditions.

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
