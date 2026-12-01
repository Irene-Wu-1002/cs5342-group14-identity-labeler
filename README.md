# Bluesky Identity-Risk Labeler

**Iteration evidence:** [Version 0, 1, 2… log](docs/ITERATION_LOG.md) records policy/code changes, measured metrics, paired improvements/regressions, limitations, and presentation notes. After each optimization, fill a copy of [the notes template](docs/ITERATION_TEMPLATE.json), then run `python3 track_iterations.py --notes path/to/your-notes.json`. The tool executes evaluation, saves version evidence under `experiments/iterations/`, and updates the log. Log version numbers are separate from the original policy-v1/v2 names. See the log for provenance and dataset-comparability rules.

An explainable, rule-based prototype that examines how a Bluesky account presents its identity and flags potential impersonation or incomplete parody/fan disclosures.

**CS 5342 — Trust & Safety, Assignment 3, Fall 2026 · Group 14**
**Team:** Irene Wu, Kanta Garg, Rita Lin, Manaswita Kodali

The current version, **policy v2**, runs offline on fictional accounts without credentials or third-party Python packages. It produces local predictions and explanations. It does not publish labels to Bluesky or automatically suspend accounts.

The optional Person 2 extension (`--advanced`) adds avatar hash similarity, bounded post-context claims/requests and non-decisive handle-history evidence; see [advanced experiments and policy limits](docs/PERSON2_ADVANCED.md). The default v2 engine and course interface are unchanged.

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

**Scenario coverage is broader than implemented detection.** For example, a case named `identity_churn` can be correctly flagged through a copied bio without the engine analyzing rename history. A matching answer on a scam case does not demonstrate scam-text detection. The annotation policy describes additional evidence such as avatar copying and history, but those detectors are not implemented in v2.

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

After the signal refinements, the existing benchmark still matches **156/156** and candidate calibration matches **20/20**. The suite now has **56 passing test methods**, including 10 new multi-case regression tests. Fresh fingerprinted runs are saved in [benchmark signal-refinement results](experiments/results/benchmark_signal_refinements/comparison.md) and [calibration signal-refinement results](experiments/results/calibration_signal_refinements/comparison.md). The new regressions were used to develop the fixes and are not independent validation.

**Interpretation:** these are development results on designed synthetic cases that were inspected during iteration. A 100% match demonstrates agreement with those fixtures, not 100% accuracy on real Bluesky accounts. Independent, previously unused evaluation data and completed human annotations are still needed.

Resource results are offline measurements. Latency includes per-record inference and explanation serialization after loading, but excludes initialization and final output-file writing. Memory is measured in a separate subprocess using `tracemalloc`, including parsing, inference, and output writing but excluding imports; it is not total process RAM/RSS. Existing timing runs overlapped other verification work and should not be used as a controlled speed comparison.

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

## 10. Repository guide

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

The project preserves the interface of the [course starter](https://github.com/cornelltech/cs5342-spring2025/tree/main/bluesky-assign3) with attribution. It is a new implementation and does not include the optional word/news/dog exercises or the starter's network label-emission helpers. GitHub supports collaboration; the final course submission also requires the specified data, supporting inputs, two-page report, slides/materials, and approximately 10-minute team demo video. Those final reporting deliverables remain separate from this README.
