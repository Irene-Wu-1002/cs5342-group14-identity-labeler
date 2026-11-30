# Baseline-v1 / policy-v2 comparison

Development comparison only. The original benchmark has been inspected and used for improvements. Candidate calibration cases are reconstructed from existing gold; team-list matching is pending.

Selected cases: 156; data SHA-256: `b80790a769d580faa97d379af6a2f45f0f1ceb03e69474367d1c2bb431ac7ce4`.

| Metric | Baseline v1 | Current v2 |
|---|---:|---:|
| Exact decisions | 129/156 | 156/156 |
| Exact accuracy | 82.7% | 100.0% |
| Coverage | 98.7% | 100.0% |
| Abstentions | 2 | 0 |
| Errors | 0 | 0 |
| needs_review: precision | 100.0% | 100.0% |
| needs_review: recall | 58.9% | 100.0% |
| needs_review: f1 | 74.2% | 100.0% |
| disclosure_needed: precision | 87.5% | 100.0% |
| disclosure_needed: recall | 77.8% | 100.0% |
| disclosure_needed: f1 | 82.4% | 100.0% |
| allow: precision | 78.8% | 100.0% |
| allow: recall | 97.8% | 100.0% |
| allow: f1 | 87.3% | 100.0% |

## Resource measurements

Offline snapshots only. Latencies are one untraced pass after loading, including per-record explanation serialization; initialization and output-file writing are excluded. Memory uses a separate tracemalloc pass including input parsing, inference and output serialization, excluding imports. This is not process RSS or a live-API benchmark. Timing is descriptive, not a stable speed claim.

| Measurement | Baseline v1 | Current v2 |
|---|---:|---:|
| mean latency (ms) | 0.942 | 1.745 |
| median latency (ms) | 0.456 | 1.701 |
| p95 latency (ms) | 2.066 | 3.352 |
| Network requests | 0 | 0 |
| Peak Python-traced bytes | 852270 | 854262 |

## Changed decisions

| Case type | Gold | Baseline | Current | Effect |
|---|---|---|---|---|
| lookalike_handle_copied_bio | needs_review | allow | needs_review | improved |
| lookalike_handle_copied_bio | needs_review | allow | needs_review | improved |
| lookalike_handle_copied_bio | needs_review | allow | needs_review | improved |
| lookalike_handle_copied_bio | needs_review | allow | needs_review | improved |
| lookalike_handle_copied_bio | needs_review | allow | needs_review | improved |
| lookalike_handle_copied_bio | needs_review | allow | needs_review | improved |
| homoglyph_display_name | needs_review | allow | needs_review | improved |
| copied_profile | needs_review | allow | needs_review | improved |
| copied_profile | needs_review | allow | needs_review | improved |
| copied_profile | needs_review | allow | needs_review | improved |
| copied_profile | needs_review | allow | needs_review | improved |
| copied_profile | needs_review | allow | needs_review | improved |
| identity_churn | needs_review | allow | needs_review | improved |
| scam_impersonation | needs_review | allow | needs_review | improved |
| scam_impersonation | needs_review | allow | needs_review | improved |
| scam_impersonation | needs_review | allow | needs_review | improved |
| scam_impersonation | needs_review | allow | needs_review | improved |
| fake_platform_support | needs_review | allow | needs_review | improved |
| fake_platform_support | needs_review | allow | needs_review | improved |
| fake_platform_support | needs_review | allow | needs_review | improved |
| fake_platform_support | needs_review | allow | needs_review | improved |
| fake_platform_support | needs_review | allow | needs_review | improved |
| empty_display_name_lookalike | needs_review | insufficient_data | needs_review | improved |
| disclosure_name_only | disclosure_needed | allow | disclosure_needed | improved |
| disclosure_name_only | disclosure_needed | allow | disclosure_needed | improved |
| same_name_ordinary | allow | disclosure_needed | allow | improved |
| empty_display_name_ordinary | allow | insufficient_data | allow | improved |

## Remaining mismatches

None on this development benchmark. This does not establish generalization or production accuracy.

## Interpretation and next steps

- Calibration cases are development fixtures, not independent validation.
- Synthetic benchmark precision reflects the designed class mix, not platform prevalence.
- Gold annotations and source data are unchanged. Team annotation/adjudication evidence remains separate.
- Full/partial disclosure priority is preserved. Contradictory disclosure/official claims need a separate policy decision.
- Avatar and identity-history metadata are preserved, but no image/history detector is claimed.
- Validate the candidate calibration list against the actual team-confirmed 20 cases.
- Before deployment claims, obtain independently annotated, previously unused cases and language/role false-positive audits.

Metric definitions: Exact accuracy includes all selected cases. Selective accuracy uses status=ok only. Per-class recall includes abstentions/errors as missed positives; undefined metrics are null.
