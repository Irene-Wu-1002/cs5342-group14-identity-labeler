# Person 2 — advanced moderation logic and experimental evidence

## Handoff / scope

Implemented against repository snapshot `f2b809437fbc2545f59fc483604d0ed22ef4a719`. The original `data.csv`, reference and snapshot files, gold values, core engine, label strings, and public course interface are unchanged. The advanced detector is opt-in (`--advanced`), so teammates can compare variants and review the policy before choosing the final run configuration. No network calls or publishing labels. Use the actual CLI flag in the demo and README submission instructions if adopting this variant.

## What changed and why

| Signal / iteration | Role and rationale | Safeguard |
|---|---|---|
| 64-bit avatar pHash, Hamming radius ≤ 6 | Image similarity can retrieve a candidate even without name/handle overlap. This is a conservative pilot threshold, not a calibrated model. | Valid equal-format hashes only; avatar resemblance alone is never corroboration. No facial recognition or live image downloading. |
| Explicit self-identity claim in post | Independent text presentation evidence can support an image-only candidate. | Reuses reference-bound self-claim parser; quotation controls; no label unless candidate exists. |
| Official/replacement claim in post | Extends the existing bio policy to bounded post-language forms. | Requires a name/handle candidate, subject binding where explicit, and central disclosure handling. Generic claims can still flag legitimate same-name accounts. |
| Direct sensitive request in post | Narrow imperative credential/payment patterns can corroborate risk for a name/handle candidate. | Does not treat generic scams, links, unrelated posts, fundraising, warnings or quotes as identity impersonation. No claim of verified phishing or financial harm. |
| Distinct previous handle and chronological timestamps | Descriptive history context for review, useful when the snapshot contains a rename from a substantially different stem. | Not corroboration or proof of recency/intent. Missing, invalid or inconsistent timestamps do not trigger it. Ordinary rebranding alone is allowed. |

**Policy iteration:** retained the central disclosure order (full disclosure → allow; partial → disclosure_needed; otherwise corroborated candidate → needs_review). A fully disclosed parody making an explicit credential request is a deliberate, documented scope limitation, not evidence the post is safe. A separate scam policy and team adjudication are needed to override disclosure. A reference DID is trusted for this identity policy only. This preserves the agreed Person 2 extension contract. The annotation guide's broader avatar-copy/rename rules are not fully implemented: the shared interface classifies image resemblance as similarity and observed history as non-decisive context here. Do not claim all Assignment 2 interventions are implemented. Cold-start coverage remains limited to the curated identity index; domain ownership and trusted secondary accounts are not verified.

## Reproduce on Python 3.10+

```bash
python3 -m unittest discover -s tests -v
python3 policy_proposal_labeler.py --advanced --output outputs/advanced.jsonl
python3 evaluate.py --data data.csv --split test --predictions outputs/advanced.jsonl
python3 run_advanced_experiment.py --output-dir outputs/person2_reproduction
```

Use a fresh experiment output directory. `results.json` and six prediction JSONL files record the measured evidence; SHA-256 fingerprints capture the inputs, frozen v1 and current source. The paired runner never sends gold annotations to the engine. The initial frozen v1 code is restored from its verified archive; v2 is current code without advanced plugin; ablations remove one family at a time. All variants use the same 156 benchmark cases; the 16 legacy dev rows are excluded from headline metrics. The archived v1 abstentions count as end-to-end misses, not successful safe outcomes.

## Measured results

| Same inspected benchmark (156) | Frozen v1 | Current v2 | V2 + advanced |
|---|---:|---:|---:|
| Exact decisions | 129/156 | 156/156 | 156/156 |
| Accuracy | 82.7% | 100% | 100% |
| Needs-review precision | 100% | 100% | 100% |
| Needs-review recall | 58.9% (33/56) | 100% | 100% |
| Needs-review F1 | 74.2% | 100% | 100% |
| Disclosure recall | 77.8% (7/9) | 100% | 100% |
| Allow recall | 97.8% (89/91) | 100% | 100% |
| Errors / abstentions | 0 / 2 | 0 / 0 | 0 / 0 |

Original v1: 22 review cases predicted allow and 1 abstention; 2 disclosure cases predicted allow; 1 allow predicted disclosure and 1 allow abstained. The exact v1 recall is 33/56, not 34/56. Prior v2 fixes account for all 27 corrected decisions; **Person 2 adds zero accuracy points on this saturated benchmark**. Advanced mode has no regressions and adds 28 avatar-pair signals, 6 history-pair signals, and 2 sensitive-request-pair signals. These are pair evidence counts, not additional correct decisions or distinct verified impersonators. Full per-class precision/recall/F1, confusion matrices and per-case explanations are in [results.json](../experiments/results/person2_advanced/results.json).

| Authored regressions (26; before payment-request refinement) | Correct |
|---|---:|
| Current v2 | 17/26 |
| V2 + advanced | 26/26 |
| Advanced without image | 24/26 |
| Advanced without post context | 17/26 |
| Advanced without history | 26/26 |

These new authored cases were written with the detector and used to verify behaviors, not blindly annotated or independent test evidence. No-history has identical decisions by design, since history is context. Examples include image-only similarity allowed; avatar + explicit identity claim routed to review; an unrelated credential request not labeled; complete parody and partial disclosure preserved; invalid hashes and ordinary renames do not establish guilt. At the time of the original advanced detector experiment, five additional test methods brought the repository to 64 passing `unittest` methods. No expected gold was changed. The subsequent payment-request refinement increased the current suite to 65 passing test methods.

### Performance and coverage

On the offline container, three untraced mean milliseconds/post passes: v2 3.32, 3.12, 3.14; advanced 5.27, 4.97, 5.19. Single paired batch p95: v2 7.83 ms, advanced 10.20 ms. Separate Python-traced peak memory (loading, inference and output, excluding imports; not process RSS): 843,321 versus 844,393 bytes. Network requests: 0 for both. This is descriptive on this machine, not live performance or a statistically stable speed claim. Both modes compare against every reference; large-scale deployment needs candidate indexing, cache and capacity evaluation. No live hashes or real-world exposure/appeal metrics are measured.

### Follow-up: payment-request parsing refinement

The subsequent refinement addresses two teammate-reported counterexamples: an ordinary request to send questions was incorrectly classified as payment-related corroboration, while a decimal monetary amount was missed.

The revised parser requires explicit monetary amounts or bounded financial objects in supported request patterns and preserves decimal amounts during clause splitting. Candidate requirements, disclosure priority, credential detection, and existing gold annotations remain unchanged.

The updated authored regression suite contains 38 cases.

| Configuration | Updated authored regressions | Accuracy |
|---|---:|---:|
| Current v2 | 23/38 | 60.53% |
| V2 + advanced | 38/38 | 100.00% |
| Advanced without image | 36/38 | 94.74% |
| Advanced without post context | 23/38 | 60.53% |
| Advanced without history | 38/38 | 100.00% |

All current configurations continue to match 156/156 designed benchmark decisions, while frozen v1 matches 129/156.

The unchanged history-ablation result is expected because history evidence is intentionally non-decisive. The image and post-context ablations demonstrate the contribution of those signal families on authored development cases.

The current repository contains 65 passing unittest methods. Reproduce the latest experiment with:

    python3 -m unittest discover -s tests -v
    python3 run_advanced_experiment.py --output-dir outputs/advanced-latest

Use a fresh output directory.

The original 26-case experiment and its saved results remain historical evidence and have not been overwritten. The updated 38-case suite is a development regression suite rather than independent validation.

See [payment-request parsing refinement](PERSON2_PAYMENT_FIX.md) for the full change description and remaining limitations.
