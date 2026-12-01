# Bluesky Identity-Risk Labeler

**Iteration evidence:** [Version 0, 1, 2… log](docs/ITERATION_LOG.md) records policy/code changes, measured metrics, paired improvements/regressions, limitations, and presentation notes. After each optimization, fill a copy of [the notes template](docs/ITERATION_TEMPLATE.json), then run `python3 track_iterations.py --notes path/to/your-notes.json`. The tool executes evaluation, saves version evidence under `experiments/iterations/`, and updates the log. Log version numbers are separate from the original policy-v1/v2 names. See the log for provenance and dataset-comparability rules.

An explainable, rule-based prototype that examines how a Bluesky account presents its identity and flags potential impersonation or incomplete parody/fan disclosures.

**CS 5342 — Trust & Safety, Assignment 3, Fall 2026 · Group 14**
**Team:** Irene Wu, Kanta Garg, Rita Lin, Manaswita Kodali

The current version, **policy v2**, runs offline on fictional accounts without credentials or third-party Python packages. It produces local predictions and explanations. It does not publish labels to Bluesky or automatically suspend accounts.

The optional advanced extension (`--advanced`) adds avatar hash similarity, bounded post-context identity claims, credential/payment request detection, and non-decisive handle-history evidence. See [advanced experiments and policy limits](docs/PERSON2_ADVANCED.md).

The latest [payment-request parsing refinement](docs/PERSON2_PAYMENT_FIX.md) improves the distinction between financial requests and ordinary nonfinancial requests, including support for decimal monetary amounts. These signals provide corroborating evidence for identity-risk review rather than definitive judgments of fraud or impersonation.

The default policy v2 engine remains the primary reproducible implementation. Advanced mode is an additional experimental configuration evaluated separately. Both preserve the course-compatible interface and produce local moderation decisions without publishing labels to Bluesky.

The latest [signal refinements](docs/SIGNAL_REFINEMENTS.md) reduce unrelated official-claim flags, recognize explicit self-identity/new-account claims, and support more natural fan/parody disclosures. The decision order and label meanings are unchanged.

## 1. The problem we want to solve

An account can use another person's or organization's name, a look-alike handle, or copied profile information to appear to be that identity. Readers may then mistake an unaffiliated account for an official source.

At the same time, resemblance is common and often legitimate. Two people can share a name. Fans can run tribute pages. Parody accounts can intentionally imitate public figures while making the joke clear. A moderation system that flags every similar name would penalize these accounts.

Our project translates the identity policy developed in Assignment 2 into an automated prototype. We focus on two questions:

1. **Does an account resemble a known identity and show additional identity-presentation evidence that warrants human review?**
2. **If an account presents itself as parody, satire, a fan page, a tribute, or an archive, is that disclosure visible in both its display name and bio?**

Handle-squatting is part of the broader identity-abuse problem, but this prototype does not determine whether someone reserved a handle in bad faith. It also does not determine intent, prove authenticity, or detect every kind of scam.

## 2. Our solution

We compare the author of an input post with a **curated reference identity index**: a list of identities against which resemblance is checked. Each reference contains a DID, handle, display name, bio, and provenance explaining where the reference came from. References are trusted because of prior curation, not because their names or bios say “official.” All references shipped here are fictional.

A few terms used throughout this README:

| Term | Meaning in this project |
|---|---|
| DID | The account identifier used to distinguish an author from an indexed reference account. Matching a reference DID identifies the indexed account itself. |
| Handle | The account's readable address, such as `alexrivera.example`. |
| Display name | The name shown on the profile, such as `Alex Rivera (Parody)`. |
| Bio | The profile's self-description. |
| Candidate | A reference identity whose name or handle resembles the author's. A candidate match alone is not grounds for review. |
| Corroborating signal | Additional presentation evidence, such as a copied bio or a recognized official-account claim. This supports review; it does not verify deception. |
| Gold decision | The expected answer in the evaluation data. It is used to score predictions and never enters the moderation engine. |

For each input, the system:

1. Loads the post and its author's profile from an offline snapshot, or retrieves public data in live mode.
2. Checks whether the required identity fields are available and whether the author is an indexed reference.
3. Finds reference candidates using name and handle resemblance.
4. Checks alternative-identity disclosures and supporting presentation signals.
5. Returns a decision, any corresponding label, and the evidence behind it.

Although the input is a **post URL**, the classification concerns **the author's profile presentation**. Default v2 rules analyze profiles only. With `--advanced`, the detector also examines bounded post-text patterns and precomputed avatar hashes; it does not download images, resolve links, or inspect conversation context.

## 3. Labels and decisions

The system emits **two label strings**. It also records four possible policy decisions and a separate execution status. These fields have different purposes:

| Policy decision (`decision`) | Output labels (`labels`) | Meaning |
|---|---|---|
| `needs_review` | `["potential-impersonation"]` | Resembles an indexed identity, has no recognized alternative-identity disclosure, and has at least one corroborating presentation signal. |
| `disclosure_needed` | `["disclosure-needed"]` | Resembles an indexed identity and has recognized disclosure in exactly one of display name or bio. |
| `allow` | `[]` | No flag under the current index and policy. This does not certify the account as authentic or harmless. |
| `insufficient_data` | `[]` | The normalized profile has a blank DID or handle, so the engine abstains. An empty display name alone does not cause abstention. |

### `potential-impersonation`: potential identity impersonation

This label requests review of identity presentation. It does **not** mean “confirmed impersonator.” Under the current rules, it requires all three conditions:

- The author resembles an indexed reference by display name or handle (or precomputed avatar hash in advanced mode).
- Neither the display name nor bio contains a recognized alternative-identity disclosure.
- At least one implemented corroborating signal is present: an official-account claim, an explicit self-identity or new-account claim, a reference-name-plus-`official` handle, or a near-copy of the reference bio. Advanced mode adds selected explicit post claims and direct sensitive requests; see its documented guardrails.

For example, our fictional reference is `Alex Rivera`. A different DID uses the display name `Alex Rivera` and bio `Official account of Alex Rivera.` The shared name creates a candidate; the bio claim supplies corroboration; the result is `needs_review` with `potential-impersonation`.

By contrast, an unrelated baker named Alex Rivera with bio `A baker living in a different city.` receives `allow`: sharing a name alone is insufficient.

An explicit official-account subject must match the reference: `Official account for my neighborhood chess club.` does not corroborate impersonation of Alex Rivera. Bare claims such as `Official account.` still count when a name/handle candidate exists. Supported statements such as `This is the real Alex Rivera.` or `This is my new account.` also support review, but do not verify who the person is or whether an actual account move occurred.

### `disclosure-needed`: incomplete alternative-identity disclosure

This label means the account has disclosed its alternative identity in one profile field but not both. Our project policy requires disclosure in **both the display name and bio**, so readers have two opportunities to understand the account's role.

Recognized categories include parody, satire, fan, tribute, and archive accounts. Recognition uses bounded English patterns; it is not a general language-understanding model.

| Display name | Bio | Decision |
|---|---|---|
| `Alex Rivera` | `Parody account. Not affiliated.` | `disclosure_needed` |
| `Alex Rivera (Parody)` | `Sharing community updates.` | `disclosure_needed` |
| `Alex Rivera (Parody)` | `Parody account. Not affiliated.` | `allow` |
| `Alex Rivera (Fan)` | `An account run by fans of Alex Rivera. Not affiliated.` | `allow` |

These examples assume an indexed Alex Rivera reference and an otherwise valid profile. The label asks for clearer disclosure; it does not establish malicious intent.

A hobby phrase such as `Bills fan`, a quoted word, or a common direct negation such as `not a parody` is not treated as account disclosure. A generic non-affiliation statement does not automatically satisfy the supported parody/fan disclosure patterns.

### No label, abstentions, and errors

An empty label list can mean either `allow` or `insufficient_data`. Inspect the structured decision rather than interpreting every `[]` as a successful clearance.

The batch runner records these execution statuses:

| `status` | Interpretation |
|---|---|
| `ok` | A substantive decision was produced: `allow`, `needs_review`, or `disclosure_needed`. It does not mean the prediction is correct. |
| `insufficient_data` | The engine explicitly abstained because a required identity value was blank. |
| `error` | Retrieval or processing failed. Both `decision` and `labels` are `null`. |

A missing required field or malformed record can produce an error rather than an abstention. Neither is silently converted to `allow`.

## 4. How policy v2 makes a decision

Rules apply in the following order. Disclosure and corroboration are evaluated separately for every candidate reference.

| Order | Condition | Result |
|---|---|---|
| 1 | Author DID or handle is blank | `insufficient_data` |
| 2 | Author DID matches an indexed reference | `allow` |
| 3 | No reference has a similar name or handle | `allow` |
| 4 | Both display name and bio disclose an alternative identity | `allow` for that candidate |
| 5 | Exactly one of those fields discloses an alternative identity | `disclosure_needed` for that candidate |
| 6 | Neither field discloses, and corroboration exists | `needs_review` for that candidate |
| 7 | Neither field discloses, and there is no corroboration | `allow` for that candidate |

When an author resembles multiple references, the final decision uses the highest priority: **`needs_review` > `disclosure_needed` > `allow`**. Evidence for each candidate remains in the output.

**Current policy tradeoff:** full or partial disclosure takes priority over corroboration for the same candidate, even if the profile also makes a contradictory official-account claim. This behavior is preserved in v2 and needs a separate team policy decision before revision.

### Finding similar names and handles

The system normalizes Unicode using NFKC and case folding, compacts punctuation/spacing in comparison forms, maps a finite set of Cyrillic look-alike characters, and handles explicit role/title words at name or handle boundaries.

- **Names:** exact match, or `SequenceMatcher` similarity of at least **0.92**.
- **Handles:** compare the component before the first `.`; exact match, or similarity of at least **0.88**.
- Nonexact comparisons require both comparison strings to have at least **six characters**.

Either name or handle resemblance creates a candidate. These thresholds are engineering choices, not probabilities of impersonation. Comparing only the handle's first component does not establish domain ownership or affiliation.

### Corroborating signals currently implemented

| Signal code | What the rule checks | What it does not establish |
|---|---|---|
| `official_claim` | A bio clause makes a bare official-account claim, or explicitly names the reference as its subject. Unrelated named subjects or qualifiers are excluded. | Whether the claim is true or the author is authorized. |
| `official_handle_claim` | The compact first handle component equals a normalized reference-name form followed by `official`. | Ownership or authorization. |
| `self_identity_claim` | An anchored bio statement explicitly presents the author as the reference, such as `I am Alex Rivera` or `This is the real Alex Rivera`. | Actual identity, intent, or authenticity. |
| `new_account_claim` | A supported self-description such as `This is my new account`, `Our new account`, or `We moved to this account`; any explicit subject must match the reference. | An actual rename, migration, prior account, or verified continuity. |
| `copied_bio` | Both normalized bios are at least 40 characters; similarity is at least 0.95; the author's bio has no recognized disclosure. | Who copied whom, permission, or intent. |

Name/handle similarity codes (`similar_name`, `similar_handle`) generate candidates; they are not independent corroboration. Keeping these evidence types separate prevents resemblance alone from triggering review.

Bio disclosures also recognize explicit account descriptions such as `This account is run by fans`, `A fan-run account`, and `This account is a parody of Alex Rivera`. Claims/disclosures are English heuristics anchored to supported self-description patterns, not unrestricted semantic analysis; quoted speech, common direct negations, and third-person discussion do not count in the tested patterns.

## 5. Run the offline demo

**Requirements:** Python 3.10 or newer. The offline implementation uses only the standard library. No API credentials, Bluesky account, Node.js, or pip installation is required.

Run from the directory containing this README:

```bash
python3 -m unittest discover -s tests -v
python3 policy_proposal_labeler.py
```

The default run loads `data.csv`, `config/snapshots.json`, and `config/protected_identities.json`, then writes `outputs/predictions.jsonl`.

Expected v2 batch summary: **172 inputs, 172 `ok`, 0 errors, 0 abstentions, mode `offline`**. This summary counts completed decisions; it is not an accuracy report. One legacy development gold decision differs from the current policy, as described below.

Exit codes are `0` for a completed batch without per-post errors, `1` for per-post failures, and `2` for configuration/data errors. Explicit abstentions alone do not cause a nonzero exit code.

### Read a prediction

An abbreviated result for the fictional official-claim example is:

```json
{
  "post_id": "https://bsky.app/profile/alexrivera-clone.example/post/synthetic01",
  "author_did": "did:plc:syntheticcase01",
  "decision": "needs_review",
  "labels": ["potential-impersonation"],
  "reasons": ["similarity_with_corroboration"],
  "status": "ok"
}
```

Full batch records also contain `pairs` with reference DIDs and detailed signals, `latency_ms`, and `network_requests`. Offline runs make no network requests.

### Use the Python interface

```python
from policy_proposal_labeler import AutomatedLabeler

labeler = AutomatedLabeler(None, "config")
url = "https://bsky.app/profile/alexrivera-clone.example/post/synthetic01"

labels = labeler.moderate_post(url)       # list[str]; retrieval failures raise
result = labeler.explain_post(url)       # structured Decision with evidence
print(result.to_dict())
```

`from pylabel import AutomatedLabeler` is also supported. `moderate_record(Post)` accepts an already normalized record. The optional first constructor argument can be an `atproto.Client`; `None` uses the built-in public HTTP reader when snapshots are absent. These interfaces preserve compatibility with the course starter; the original starter's network label-emission harness is not included.

## 6. Evaluation: what we measure and why

Evaluation asks whether predictions match our written identity policy, how often the system misses review cases or flags legitimate accounts, and how much local processing it requires.

### Data and expected answers

All shipped profiles, handles, and posts are fictional. Handles use `.example`; synthetic post identifiers must not be requested from Bluesky. The reference index contains **17 identities**: the original fictional Alex Rivera development reference plus 16 benchmark references.

| Dataset | Size | Purpose and limitation |
|---|---:|---|
| `data.csv`, `split=dev` | 16 | Original regression cases for known behavior. One retains a legacy v1 gold decision that conflicts with v2 policy. |
| `data.csv`, `split=test` | 156 | Synthetic benchmark covering 23 scenario types. Despite the split name, it has informed development and is not an independent held-out test. |
| `calibration/cases.csv`, `split=calibration` | 20 | Reconstructed engineering cases: 15 dev rows plus five benchmark rows. They overlap existing data and are pending comparison with the team's confirmed case list. |

The 156-case benchmark contains:

| Expected decision | Cases | Example scenarios |
|---|---:|---|
| `needs_review` | 56 | Look-alike handles, copied profiles, fake support, impersonating scam accounts, renamed accounts. |
| `disclosure_needed` | 9 | Bio-only or name-only alternative-identity disclosure. |
| `allow` | 91 | Reference accounts, fully disclosed parody/fan accounts, shared names, legitimate staff/sub-accounts, mentions of a reference, unrelated accounts. |

`build_eval_dataset.py` defines the cases and designed gold decisions. The `notes` column explains each scenario; [annotation guidelines](docs/ANNOTATION_GUIDELINES.md) give the full case list and human decision rules.

**Scenario coverage is broader than implemented detection.** A correct classification does not necessarily demonstrate detection of every behavior described by a case type. For example, an `identity_churn` case can be correctly flagged through a copied bio without verifying an actual account rename.

The default v2 implementation uses name and handle resemblance, disclosure rules, copied bios, and supported identity-presentation claims. The optional advanced extension additionally evaluates supplied avatar hashes, bounded post-context claims and sensitive requests, and recorded handle-history information.

Avatar similarity can establish an identity candidate but cannot independently trigger review. Handle-history evidence is explanatory and does not independently change a moderation decision. Sensitive requests provide limited corroboration for resembling accounts rather than general scam detection.

Neither configuration verifies domain ownership, actual account migration, authorization, fraudulent intent, or the authenticity of an account. Consequently, benchmark agreement should be interpreted as consistency with the designed policy cases, not comprehensive detection of all underlying harmful behaviors.

### Scoring method

`evaluate.py` joins predictions to gold decisions using the exact input URL (`post_id == URL`). Gold fields never enter inference. The evaluator rejects missing or duplicate predictions and inconsistent decision/status/label combinations.

| Metric | Definition | Why we report it |
|---|---|---|
| Exact accuracy | Correct decisions / all selected inputs | Overall policy agreement; errors and abstentions remain visible. An abstention is correct only when the gold decision is also `insufficient_data`. |
| Per-class precision | TP / (TP + FP) | For review cases: how often a review flag is justified by gold. False positives can burden legitimate accounts. |
| Per-class recall | TP / (TP + FN) | For review cases: how many gold review cases are caught. Errors and abstentions on those cases count as misses. |
| Per-class F1 | 2TP / (2TP + FP + FN) | Summarizes precision and recall for each substantive class. |
| Coverage | Inputs with `status=ok` / all selected inputs | How often the system reaches a substantive decision. |
| Selective accuracy | Correct `status=ok` decisions / all `status=ok` decisions | Accuracy among covered cases; must be read alongside coverage. |
| Confusion matrix and case-type results | Counts of expected versus predicted outcomes, plus scenario-level matches | Shows which mistakes are hidden by an overall score. |
| Latency | Mean, median, and p95 milliseconds per input | Describes local processing time. |
| Memory and requests | Peak Python-traced bytes in a separate pass; attempted network-request count | Describes measured resource use and confirms offline operation. |

TP, FP, and FN mean true positives, false positives, and false negatives for the class being scored. Undefined precision/recall/F1 values are recorded as `null` rather than fabricated as zero or one.

### Compare the baseline with policy v2

The original v1 source is frozen in `experiments/baseline_v1/source.zip` with integrity hashes. `run_experiment.py` runs the archived v1 and current source on identical selected CSV rows, snapshots, and references. It saves predictions, metrics, case-level changes, resource measurements, and source/input fingerprints.

Choose a new, unused output directory for each comparison:

```bash
python3 run_experiment.py --output-dir experiments/results/my-benchmark-run
python3 run_experiment.py --data calibration/cases.csv --split calibration --output-dir experiments/results/my-calibration-run
```

Each directory contains `baseline.jsonl`, `current.jsonl`, `comparison.json`, `comparison.md`, `case_results.csv`, and `manifest.json`. The runner refuses nonempty output directories and checks for source/input changes during execution.

To score predictions from the default demo or inspect remaining mistakes:

```bash
python3 evaluate.py --data data.csv --split test --predictions outputs/predictions.jsonl
python3 case_report.py --mistakes
```

### Recorded development results

The saved [156-case benchmark comparison](experiments/results/benchmark_v2/comparison.md) reports:

| Measurement | Frozen v1 | Policy v2 |
|---|---:|---:|
| Exact decisions matched | 129/156 | 156/156 |
| Exact accuracy | 82.7% | 100.0% |
| `needs_review` precision | 100.0% | 100.0% |
| `needs_review` recall | 58.9% | 100.0% |
| `needs_review` F1 | 74.2% | 100.0% |
| Coverage | 98.7% | 100.0% |
| Abstentions / errors | 2 / 0 | 0 / 0 |

There were **27 improvements and no regressions on that benchmark**. The overlapping [20-case calibration comparison](experiments/results/calibration_v2/comparison.md) improved from 15/20 to 20/20.

After the signal refinements, the existing benchmark still matches **156/156** and the reconstructed calibration set matches **20/20**. Fingerprinted runs are saved in [benchmark signal-refinement results](experiments/results/benchmark_signal_refinements/comparison.md) and [calibration signal-refinement results](experiments/results/calibration_signal_refinements/comparison.md).

Subsequent integration of the advanced detector and its payment-request parsing refinement increased the repository's test suite to **65 passing unittest methods**. These tests cover policy decisions, signal extraction, input validation, dataset integrity, retrieval behavior, evaluation accounting, iteration tracking, and advanced detector regressions.

The latest advanced experiment preserves all 156 correct benchmark decisions while addressing additional authored edge cases. These regressions were used to develop and verify the implementation and are not independent validation.

### Advanced detector and ablation results

The advanced detector was evaluated against the frozen v1 implementation and the current default v2 implementation using identical benchmark inputs.

| Configuration | Synthetic benchmark (156) | Advanced regression cases (38) |
|---|---:|---:|
| Frozen v1 | 129/156 | Not reported |
| Current v2 | 156/156 | 23/38 |
| V2 + advanced | 156/156 | 38/38 |
| Advanced without image evidence | 156/156 | 36/38 |
| Advanced without post-context evidence | 156/156 | 23/38 |
| Advanced without history evidence | 156/156 | 38/38 |

The advanced detector does not improve accuracy on the existing 156-case benchmark because default v2 already matches every designed gold decision. Its additional value is demonstrated through authored regression cases targeting image similarity, identity claims, sensitive requests, disclosure handling, and unrelated-account safeguards.

Removing image evidence reduces regression accuracy from 38/38 to 36/38, while removing post-context evidence reduces it to 23/38. Removing history evidence does not change decisions because history is intentionally non-decisive.

The latest payment-request refinement addresses two observed counterexamples: ordinary nonfinancial requests incorrectly treated as payment requests, and decimal monetary amounts that were previously missed. The refinement requires explicit monetary amounts or bounded financial objects in supported request patterns.

To reproduce the latest advanced experiment:

    python3 run_advanced_experiment.py --output-dir outputs/my-advanced-run

Use a new output directory for each run. The experiment generates results.json and prediction JSONL files for the compared configurations.

See [advanced detector documentation](docs/PERSON2_ADVANCED.md) and [payment-request refinement](docs/PERSON2_PAYMENT_FIX.md) for implementation details, historical results, and limitations.

The 38 regression cases are authored development tests, not an independent estimate of real-world classification accuracy.

**Interpretation:** these are development results on designed synthetic cases that were inspected during iteration. A 100% match demonstrates agreement with those fixtures, not 100% accuracy on real Bluesky accounts. Independent, previously unused evaluation data and completed human annotations are still needed.

Resource results are offline measurements. Latency includes per-record inference and explanation serialization after loading, but excludes initialization and final output-file writing. Memory is measured in a separate subprocess using `tracemalloc`, including parsing, inference, and output writing but excluding imports; it is not total process RAM/RSS. Existing timing runs overlapped other verification work and should not be used as a controlled speed comparison.

### Computational efficiency and scalability

The labeler evaluates each input against a curated reference identity index. For N posts and R protected identities, the number of candidate comparisons scales approximately with N × R, excluding the variable cost of individual string comparisons and optional signal detectors.

The current offline evaluation processes 172 input records against a reference index containing 17 fictional identities. Name and handle normalization, string similarity, disclosure parsing, and bounded rule-based checks avoid the computational cost of large language models or neural network inference.

The advanced detector adds comparisons of supplied avatar hashes and additional text-pattern checks. These operations introduce additional processing but do not require image downloading, GPU inference, external model APIs, or network requests in offline mode.

The experiment runner records mean, median, and p95 decision latency, peak Python-traced memory, and network-request counts. Offline snapshots, reference profiles, and accumulated predictions contribute to memory usage as the dataset grows.

The measured results demonstrate reproducible local execution on the supplied dataset. They do not establish production-scale throughput, total process memory consumption, or performance under live network conditions.

For a larger deployment, potential optimizations include indexed candidate retrieval, incremental processing, bounded caches, and streaming prediction output. These are future scalability improvements rather than features implemented or evaluated in the current prototype.

### Human annotation workflow

The repository provides annotation tools, but completed independent annotation batches and adjudication evidence are not present. The workflow is therefore a **planned validation step**, not a completed result:

1. Generate blind batches. With the default four annotators, each gets 34 unique cases plus the same 20 overlap cases; gold answers, case types, and notes are hidden.
2. Annotators independently fill `annotator_decision`, following the written guidelines.
3. Merge annotations to report agreement with designed gold (Cohen's kappa per annotator), agreement among annotators (Fleiss' kappa on shared cases), and disagreements.
4. Discuss disagreements, retain adjudication evidence, and require unanimous team agreement before treating a gold decision as final. Rewrite or remove unresolved ambiguous cases.

```bash
python3 annotation_tools.py make-batches
# Fill annotation/batch_<name>.csv before merging.
python3 annotation_tools.py merge
```

The legacy dev row `missing_identity` retains its original gold of `insufficient_data`, although its DID and handle are valid and only its display name is empty. V2 returns `allow`, consistent with the written empty-name policy. This discrepancy is documented and tested; the original gold has not been silently changed. Evaluate `--split dev` to see it explicitly.

## 7. Input files and reproducibility

| File | Contents and contract |
|---|---|
| `data.csv` | Required `URL`; optional labels, gold decision, split, case type, and annotation metadata. Repeated or empty URLs are rejected. |
| `config/protected_identities.json` | List of objects containing a `profile` and `provenance`. Profiles require string `did`, `handle`, `display_name`, and `bio`. Replace fictional references before real-data experiments. |
| `config/snapshots.json` | Map from each exact URL to a normalized post with `post_id`, `text`, and `author`. `post_id` must equal the URL. An empty bio is valid; a missing required bio field is a schema error. |
| `outputs/predictions.jsonl` | One structured prediction per input, including evidence, execution status, latency, and request count. |

When `snapshots.json` exists in the input directory, offline mode is exclusive: a missing snapshot causes an error instead of a network fallback. This keeps experiments reproducible.

To intentionally rebuild the synthetic benchmark after changing its case definitions:

```bash
python3 build_eval_dataset.py
```

This rewrites the benchmark rows, snapshots, and benchmark references while retaining original development fixtures. It is a dataset-maintenance command, not required for the demo.

## 8. Optional real-data experiments

Use a separate configuration directory containing a genuinely curated `protected_identities.json` and a CSV of real post URLs. Without a `snapshots.json` in that directory, the reader retrieves public data in live mode:

```bash
python3 policy_proposal_labeler.py --data private-data/real-posts.csv --input-dir config/live --output outputs/live.jsonl
```

The built-in reader uses public handle resolution, post lookup, and profile lookup, with a 15-second request timeout and in-memory caches. It does not fetch links in post text or image URLs. These read-only calls do not publish moderation labels.

For a repeatable evaluation, collect snapshots first:

```bash
python3 collect_snapshots.py --data private-data/real-posts.csv --output config/live/snapshots.json
python3 policy_proposal_labeler.py --data private-data/real-posts.csv --input-dir config/live --output outputs/snapshot-run.jsonl
```

Collection also writes `.errors.json` and `.meta.json` files with failures, UTC collection times, and request counts. Preserve failed inputs in reporting. A retrieved profile reflects collection-time presentation, which may differ from its state when the post was published.

`config/live/` and `private-data/` are ignored by Git. Select and document any real-data submission inputs deliberately, including provenance and collection time. If live retrieval encounters certificate errors, configure Python to use a valid trusted CA bundle; do not disable certificate verification. The offline demo is unaffected.

## 9. Limitations and next steps

- **Limited identity coverage:** only identities in the curated index can become targets. `allow` is a scoped outcome, not an authenticity certificate.
- **English heuristics:** disclosure, role/title, and official-claim patterns can miss unfamiliar wording or languages. Character-confusable handling is finite.
- **Limited image and history evidence:** `--advanced` compares supplied 64-bit avatar hashes and describes recorded handle changes. It cannot compute live image hashes, verify the origin or recency of history, or infer identity from faces. History alone does not change decisions.
- **No general scam or intent detection:** advanced mode recognizes narrow direct credential/payment request patterns in resembling accounts; it does not verify phishing, transactions, coordinated behavior, domain ownership, or handle-squatting intent.
- **Disclosure conflicts:** disclosure currently takes precedence over conflicting corroboration within a candidate pair.
- **Local outputs only:** public label publication, operational review queues, enforcement, and appeals are not implemented.
- **Validation remains incomplete:** the current benchmark was used for development; calibration cases overlap it; team-list confirmation and completed independent annotations remain pending.

Next steps are to resolve disclosure conflicts with concrete policy examples, confirm the team's calibration list, retain human annotation/adjudication records, and evaluate previously unused cases across languages and legitimate affiliation scenarios. The advanced detector has authored regression and same-input benchmark evidence, but needs independently annotated evaluation before deployment.

### Ethical considerations and deployment safeguards

Identity resemblance is not proof of impersonation. People may legitimately share names, work for an organization, operate fan or parody accounts, or use similar profile information. Incorrect moderation labels could damage reputations, suppress legitimate expression, or disproportionately affect users whose names or languages are poorly supported by the normalization rules.

To reduce these risks, the default policy separates candidate resemblance from corroborating identity-presentation evidence. Resemblance alone does not trigger a review label. The advanced detector similarly treats avatar similarity as candidate evidence and recorded handle history as non-decisive context.

The label `potential-impersonation` communicates uncertainty and identifies accounts that may warrant human review rather than asserting that impersonation has occurred. The `disclosure-needed` label identifies incomplete alternative-identity disclosures under the project's policy. An `allow` decision does not certify authenticity.

The current policy prioritizes recognized fan/parody disclosures, even when some conflicting corroborating signals are present. This protects legitimate alternative-identity accounts but could also be exploited by deceptive accounts. Resolving conflicting evidence requires further policy review and independent testing.

The prototype produces local predictions and explanations only. It does not publish public accusations, suspend accounts, or perform automatic enforcement. All shipped evaluation identities are fictional, reducing the risk of attributing fabricated harmful behavior to real individuals.

Before deployment, the labeler would require independently validated evaluation data, broader language and identity coverage, verified reference provenance, human review procedures, correction and appeal mechanisms, and monitoring for false positives and misuse.

## 10. Repository guide and submission file inventory

The following inventory describes the source code, configuration, evaluation data, tests, documentation, and archived experimental evidence included in the repository.

### Entry points and developer tools

| File | Purpose |
|---|---|
| `README.md` | Project overview, policy, setup, testing, results, limitations, and submission inventory. |
| `policy_proposal_labeler.py` | Required assignment entry point and public AutomatedLabeler interface. |
| `evaluate.py` | Computes accuracy, precision, recall, F1, coverage, confusion matrices, latency, and evaluation accounting. |
| `case_report.py` | Reports scenario-level results and individual classification mistakes. |
| `run_experiment.py` | Reproducible paired comparison of frozen v1 and current v2, including resource measurements. |
| `run_advanced_experiment.py` | Compares v1, v2, advanced mode, and advanced signal ablations. |
| `build_eval_dataset.py` | Deterministically generates synthetic benchmark cases and designed gold decisions. |
| `collect_snapshots.py` | Optional read-only collection of public Bluesky posts and profile snapshots. |
| `annotation_tools.py` | Generates blind annotation batches and calculates annotator agreement. |
| `track_iterations.py` | Archives implementation versions, evaluation results, and iteration comparisons. |
| `requirements.txt` | Documents Python dependency requirements. |
| `.gitignore` | Excludes generated outputs, private data, and local development artifacts. |
| `.github/workflows/tests.yml` | Automated GitHub test workflow. |

### Core implementation

| File | Purpose |
|---|---|
| `identity_labeler/__init__.py` | Package initialization. |
| `identity_labeler/engine.py` | Central policy decisions, candidate aggregation, and moderation label mapping. |
| `identity_labeler/signals.py` | Identity normalization, similarity, disclosure parsing, and identity-claim rules. |
| `identity_labeler/models.py` | Shared profile, post, signal, and decision data contracts. |
| `identity_labeler/client.py` | Read-only Bluesky retrieval and profile/post access. |
| `identity_labeler/io.py` | Input parsing, schema validation, and snapshot handling. |
| `identity_labeler/runner.py` | Batch execution, prediction output, and execution accounting. |
| `identity_labeler/advanced.py` | Optional avatar hash, post-context, credential/payment request, and history evidence detection. |
| `pylabel/__init__.py` | Course-compatible package interface. |
| `pylabel/automated_labeler.py` | Adapter for the course-compatible AutomatedLabeler interface. |

### Data and configuration

| File | Purpose |
|---|---|
| `data.csv` | Required assignment dataset containing 16 development and 156 synthetic benchmark cases. |
| `config/protected_identities.json` | Curated fictional reference identities and provenance. |
| `config/snapshots.json` | Offline normalized post and profile fixtures. |
| `calibration/README.md` | Calibration dataset provenance and limitations. |
| `calibration/cases.csv` | Reconstructed 20-case engineering calibration dataset. |
| `calibration/cases_complete.json` | Structured calibration case details. |
| `calibration/cases_complete.md` | Human-readable calibration case details. |

### Automated tests

| File | Purpose |
|---|---|
| `tests/test_advanced.py` | Advanced detector behavior, ablations, hash validation, sensitive-request parsing, and policy safeguards. |
| `tests/test_dataset.py` | Dataset integrity, deterministic generation, split separation, and gold-label consistency. |
| `tests/test_iterations.py` | Historical iteration tracking and comparison correctness. |
| `tests/test_labeler.py` | Core moderation policy, course interface, input validation, and retrieval behavior. |
| `tests/test_policy_v2.py` | V2 policy regressions and evaluation accounting. |
| `tests/test_signal_refinements.py` | Identity-claim and disclosure refinement regressions. |

Run the complete suite with:

    python3 -m unittest discover -s tests -v

The current repository contains 65 passing test methods.

### Supporting documentation

| File | Purpose |
|---|---|
| `docs/ANNOTATION_GUIDELINES.md` | Designed gold decisions, human annotation guidelines, scenario coverage, and planned validation. |
| `docs/GITHUB_SETUP.md` | Repository collaboration and GitHub setup instructions. |
| `docs/HANDOFF.md` | Integration and team handoff guidance. |
| `docs/IMPLEMENTATION_V2.md` | V2 implementation decisions, changes, and evaluation evidence. |
| `docs/ITERATION_LOG.md` | Historical policy/code iterations and measured results. |
| `docs/ITERATION_TEMPLATE.json` | Structured template for recording additional iterations. |
| `docs/PERSON2_ADVANCED.md` | Advanced detector design, historical experiments, ablations, and limitations. |
| `docs/PERSON2_PAYMENT_FIX.md` | Latest payment-request parsing refinement and regression evidence. |
| `docs/PERSON_2_INTERFACE.md` | Advanced detector integration contract. |
| `docs/POLICY_AND_ITERATIONS.md` | Policy development history, decisions, and implementation trade-offs. |
| `docs/REPORT_OUTLINE.md` | Planning outline for the separate assignment report. |
| `docs/SIGNAL_REFINEMENTS.md` | Identity-claim and disclosure refinements, tests, and limitations. |

### Frozen baseline

| File | Purpose |
|---|---|
| `experiments/baseline_v1/source.zip` | Frozen original v1 implementation used for reproducible comparisons. |
| `experiments/baseline_v1/manifest.json` | Baseline provenance and integrity fingerprints. |

### Archived iteration evidence

The directories `experiments/iterations/v0/`, `experiments/iterations/v1/`, and `experiments/iterations/v2/` preserve historical implementation versions. Their version numbers are separate from the original policy-v1/v2 naming.

Each iteration directory contains the following files:

| File within each iteration directory | Purpose |
|---|---|
| `source.zip` | Archived implementation source. |
| `manifest.json` | Version and input integrity information. |
| `record.json` | Structured iteration notes and recorded results. |
| `comparison.json` | Evaluation and comparison metrics. |
| `changes.csv` | Case-level changes between comparable iterations. |
| `data.csv` | Evaluation dataset used for the iteration. |
| `original_data.csv` | Preserved original dataset. |
| `predictions.jsonl` | Archived moderation predictions. |
| `config/protected_identities.json` | Reference identities used by the iteration. |
| `config/snapshots.json` | Input snapshots used by the iteration. |

Historical artifacts are retained as evidence of development and should not be overwritten to make earlier results match the current implementation.

### Archived baseline comparison experiments

The following directories contain saved paired experiments:

| Directory | Purpose |
|---|---|
| `experiments/results/benchmark_v2/` | Frozen v1 versus v2 benchmark comparison. |
| `experiments/results/calibration_v2/` | Frozen v1 versus v2 calibration comparison. |
| `experiments/results/benchmark_signal_refinements/` | Benchmark comparison after identity-signal refinements. |
| `experiments/results/calibration_signal_refinements/` | Calibration comparison after identity-signal refinements. |

Each directory contains:

| File | Purpose |
|---|---|
| `baseline.jsonl` | Frozen baseline predictions. |
| `current.jsonl` | Predictions from the evaluated current implementation. |
| `comparison.json` | Structured evaluation and comparison metrics. |
| `comparison.md` | Human-readable comparison results. |
| `case_results.csv` | Individual case outcomes and changes. |
| `manifest.json` | Experiment configuration and source/input fingerprints. |

### Archived advanced experiment

The directory `experiments/results/person2_advanced/` preserves the original advanced detector experiment.

| File | Purpose |
|---|---|
| `results.json` | Benchmark metrics, authored regression results, ablation results, and experiment evidence. |
| `v1.jsonl` | Frozen v1 predictions. |
| `v2.jsonl` | Default v2 predictions. |
| `advanced.jsonl` | Advanced detector predictions. |
| `without_image.jsonl` | Predictions with image evidence disabled. |
| `without_post_context.jsonl` | Predictions with post-context evidence disabled. |
| `without_history.jsonl` | Predictions with history evidence disabled. |

This archived experiment predates the latest payment-request refinement. Its original 26-case regression results are historical evidence. The updated 38-case experiment can be reproduced using run_advanced_experiment.py, and its results are documented in docs/PERSON2_PAYMENT_FIX.md.

### Generated outputs

The following files and directories are generated during execution and are not required as pre-existing inputs:

| Location | Purpose |
|---|---|
| `outputs/predictions.jsonl` | Default batch predictions and explanations. |
| `outputs/<advanced-run>/` | Newly generated advanced experiment results and predictions. |
| `experiments/results/<new-run>/` | Newly generated paired comparison results. |
| `annotation/` | Generated annotation batches and agreement-analysis artifacts when the annotation workflow is used. |

### Attribution and submission scope

The project preserves the interface of the [course starter](https://github.com/cornelltech/cs5342-spring2025/tree/main/bluesky-assign3) with attribution. It is a new implementation and does not include the optional word/news/dog exercises or the starter's network label-emission helpers.

The implementation includes the required policy_proposal_labeler.py and data.csv files, supporting Python modules, offline configuration, tests, documentation, and archived experimental evidence.

| Location | Purpose |
|---|---|
| `policy_proposal_labeler.py` | Assignment entry point and public `AutomatedLabeler` interface. |
| `identity_labeler/engine.py` | Central policy decisions, label mapping, and candidate aggregation. |
| `identity_labeler/signals.py` | Name/handle normalization, disclosure parsing, and corroborating rules. |
| `identity_labeler/models.py` | Shared immutable profile, post, signal, and decision contracts. |
| `identity_labeler/client.py`, `io.py`, `runner.py` | Public retrieval, input validation, and batch execution. |
| `identity_labeler/advanced.py` | Optional avatar, post-context and history evidence detector. |
| `pylabel/` | Course-compatible import adapters. |
| `build_eval_dataset.py`, `collect_snapshots.py` | Synthetic dataset generation and optional real-data snapshot collection. |
| `run_advanced_experiment.py` | Paired v1/v2/advanced benchmark, ablations, and resource evidence. |
| `evaluate.py`, `case_report.py`, `run_experiment.py` | Strict scoring, scenario-level analysis, and reproducible v1/v2 comparison. |
| `annotation_tools.py` | Blind annotation batches and agreement analysis. |
| `calibration/`, `experiments/` | Candidate development fixtures, frozen baseline, and saved results. |
| `tests/` | Regression, dataset-integrity, policy, and evaluation-accounting checks. |
| `docs/` | Detailed policy, annotation, integration, and reporting notes. |

For more detail, see [annotation guidelines](docs/ANNOTATION_GUIDELINES.md), [v2 implementation and iteration evidence](docs/IMPLEMENTATION_V2.md), [latest signal refinements](docs/SIGNAL_REFINEMENTS.md), [policy history](docs/POLICY_AND_ITERATIONS.md), [detector interface](docs/PERSON_2_INTERFACE.md), [integration checklist](docs/HANDOFF.md), and [GitHub setup](docs/GITHUB_SETUP.md).

The project preserves the interface of the [course starter](https://github.com/cornelltech/cs5342-spring2025/tree/main/bluesky-assign3) with attribution. It is a new implementation and does not include the optional word/news/dog exercises or the starter's network label-emission helpers.
