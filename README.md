# Bluesky identity-risk labeler

CS 5342 Assignment 3, Fall 2026 — Group 14

Team: Irene Wu, Kanta Garg, Rita Lin, Manaswita Kodali.

An offline-first Python prototype based on our Assignment 2 identity impersonation
policy. It flags **potential impersonation for review** and incomplete alternative
identity disclosures. It does not establish intent, remove accounts, or publish
labels. A post is the input unit; the classification concerns its author's public
identity presentation relative to a curated reference identity.

## Quick start

Requires Python 3.10 or newer. The baseline uses only the standard library; no
credentials, Node.js, Bluesky account, or pip packages are needed for the offline
demo. Run these commands from the project directory:

```bash
python3 -m unittest discover -s tests -v
python3 policy_proposal_labeler.py
python3 policy_proposal_labeler.py --advanced --output outputs/advanced.jsonl
```

`data.csv` has two splits (column `split`): **16 `dev` regression examples**,
which the unit tests require the baseline to match exactly, and the **156-post
`test` evaluation set**, which is held out for measuring accuracy (see
[Evaluation dataset](#evaluation-dataset)). All fictional handles use
`.example`; synthetic DIDs and record keys must not be requested from Bluesky.
Expected baseline summary: 172 total, 169 `ok`, 3 `insufficient_data`, 0 errors,
mode `offline`. The incomplete cases are intentional. Exit status is 0 for a completed
batch (including explicit insufficient-data outcomes), 1 for per-post failures,
and 2 for configuration errors.

Predictions are written to `outputs/predictions.jsonl`. Every line includes the
post and author IDs, decision, labels, reasons, candidate-target evidence,
status, local latency in milliseconds, and attempted network-request count.
The output directory is ignored by Git.

## Policy implemented today

1. Load a curated protected-identity index with provenance.
2. Retrieve a post plus its author's profile, or load the same information from
   an offline snapshot. NFKC/casefold normalizes names and handles.
3. Generate candidate-target pairs from display-name or handle-stem resemblance.
4. Collect independent corroboration: explicit official-account bio claims,
   an exact target-name-plus-`official` handle, or a closely copied long bio.
5. Apply centralized decisions:
   - Exact reference DID: `allow`, a trusted-index match.
   - Complete name-and-bio alternative identity disclosure: `allow`.
   - Partial disclosure on a lookalike: `disclosure_needed` → `disclosure-needed`.
   - Similarity plus corroboration, without disclosure: `needs_review` →
     `potential-impersonation`.
   - Similarity alone: `allow`, with a reason documenting that similarity is
     insufficient. No candidate: `allow` within the index's limited scope.
   - Missing author DID, handle, or display name: `insufficient_data`.

`allow` means no review/correction output under this prototype, **not proof of
authenticity or an assessment of all harms**. Labels are local review outputs.
Our Assignment 2 policy keeps unconfirmed review cases internal; there is no
public label emission code in this project.

English disclosure recognition includes parody, satire, fan, tribute, archive,
and “best of” presentation. Common direct negations such as “not a parody” do
not count as disclosures. This is a heuristic, not a language understanding model.

## Evaluation dataset

Built by `build_eval_dataset.py` (deterministic, standard library only). It
writes the `split=test` rows of `data.csv`, their snapshots in
`config/snapshots.json`, and 16 fictional protected identities in
`config/protected_identities.json`. Development rows and Alex Rivera are kept
unchanged. Rerun it after editing a case:

```bash
python3 build_eval_dataset.py
python3 policy_proposal_labeler.py                 # predictions for all 172 rows
python3 case_report.py --mistakes                  # per-case-type results on the test split
```

The 156 test cases: 56 `needs_review`, 9 `disclosure_needed`, 91 `allow`, across
23 case types that each stress one signal or failure mode. Positives include
look-alike handles, Cyrillic and zero-width characters, copied profiles,
renamed old accounts, "we moved" claims, fake platform support, and scams run
from an impersonating account. Negatives include the real accounts, disclosed
parody and fan accounts, people who share a name, staff, official sub-accounts,
posts that only mention an identity, similarly named organizations, and scams
posing as nobody. The gold rules, the annotation process (blind batches, 20
overlap cases, unanimous adjudication) and the full case list are in
[docs/ANNOTATION_GUIDELINES.md](docs/ANNOTATION_GUIDELINES.md). The `notes`
column of `data.csv` explains each case.

Snapshot authors also carry `avatar_phash`, `created_at`, `followers_count`,
`previous_handles` and `handle_changed_at` for Person 2's detectors. The
baseline loader ignores these fields.

Annotation workflow:

```bash
python3 annotation_tools.py make-batches   # annotation/batch_<name>.csv for each teammate
python3 annotation_tools.py merge          # agreement (Cohen's/Fleiss' kappa) + disagreements.csv
```

## Course starter compatibility

We inspected the [course starter repository](https://github.com/cornelltech/cs5342-spring2025/tree/main/bluesky-assign3).
The PDF calls the files `automated-labeler.py` / `test-labeler.py`; the repository
actually uses `pylabel/automated_labeler.py` / `test_labeler.py`.

The following public signatures are preserved:

```python
from policy_proposal_labeler import AutomatedLabeler
# Also supported: from pylabel import AutomatedLabeler

labeler = AutomatedLabeler(None, "config")
labels = labeler.moderate_post(url)  # list[str]
decision = labeler.explain_post(url)  # structured outcome for evaluation
```

The first argument can be an optional `atproto.Client` or `None`. No SDK is
required by the default public HTTP reader. A separate `moderate_record(Post)`
method supports normalized inputs from Person 3. `moderate_post` raises retrieval
errors; an empty list can also mean insufficient data, so evaluation must use
the structured outcome and status rather than interpreting every `[]` as safe.

This is a new implementation inspired by the starter interface, with attribution;
it does not copy or complete the optional Part 0 word/news/dog exercises. The
original harness imports network label-emission helpers which are not included
here. Use the commands above, rather than replacing the original harness blindly.

## Input and output contracts

- `data.csv`: required `URL`; optional `Labels` (JSON list), `gold_decision`,
  `case_type`, `source`, and team annotation fields. Ground truth never enters
  the moderation engine. Repeated or empty URLs are rejected.
- `config/protected_identities.json`: list of objects containing `profile` and
  `provenance`. Each profile has string `did`, `handle`, `display_name`, and `bio`;
  `avatar` is optional. Replace the fictional index for real experiments. A
  custom domain or lack of verification is not evidence of a violation.
- `config/snapshots.json`: object mapping each exact input URL to a normalized
  post. A post has `post_id` equal to that URL, `text`, and an `author` profile.
  An empty bio is valid; a missing bio field is a schema error. If this file is
  present, offline mode is exclusive: missing URLs never fall back to the network.
- `outputs/*.jsonl`: predictions only; Person 4 joins them to ground truth by
  `post_id == URL`. Error records use `labels: null`, `decision: null`, and an
  explicit `error` status. Insufficient-data cases remain separate from successes.

## Real-data retrieval

The public reader uses `com.atproto.identity.resolveHandle`,
`app.bsky.feed.getPosts`, and `app.bsky.actor.getProfile` on the public AppView.
It has a 15-second request timeout and in-memory post/profile caches. It supports
Bluesky HTTPS post URLs and `at://.../app.bsky.feed.post/...` URIs. It never fetches
links in post text or image URLs. See [Bluesky API documentation](https://docs.bsky.app/)
and [public API guidance](https://github.com/bluesky-social/bsky-docs/blob/main/docs/advanced-guides/api-directory.mdx).

For live mode, make a separate input directory containing only a **real curated**
`protected_identities.json` and a CSV of real post URLs:

```bash
python3 policy_proposal_labeler.py --data private-data/real-posts.csv --input-dir config/live --output outputs/live.jsonl
```

For reproducible offline experiments, collect snapshots first:

```bash
python3 collect_snapshots.py --data private-data/real-posts.csv --output config/live/snapshots.json
python3 policy_proposal_labeler.py --data private-data/real-posts.csv --input-dir config/live --output outputs/snapshot-run.jsonl
```

Collection writes companion `.errors.json` and `.meta.json` files (UTC collection
times and request counts) and returns nonzero if any
post failed. Do not drop failed inputs silently. Current profiles can change
after a post was published; snapshots represent collection-time context.
`config/live/` and `private-data/` are ignored to keep unreviewed real-data files
out of the initial GitHub upload. The team must deliberately select the final
submission data and document provenance and collection time.

On this development Mac, Python's default certificate store was incomplete.
The live retrieval smoke test succeeded with the system CA bundle, without
disabling certificate verification:

```bash
SSL_CERT_FILE=/etc/ssl/cert.pem python3 policy_proposal_labeler.py --data private-data/real-posts.csv --input-dir config/live
```

Only use that path where the OS provides a valid CA bundle. On another machine,
use its trusted Python/system certificate configuration. Offline mode is unaffected.

## Team handoff

- Person 1: main API, baseline policy, public retrieval, batch runner, integration.
- Person 2: implement `identity_labeler/advanced.py` via
  [the detector contract](docs/PERSON_2_INTERFACE.md), preserving core interfaces.
- Person 3: curate the approximately 150-post dataset, define annotation rules,
  obtain shared annotations, and replace development snapshots with test inputs.
- Person 4: implement metrics, latency/memory experiments, visualizations, and
  empirical error analysis using the structured predictions.

See [policy scope and iterations](docs/POLICY_AND_ITERATIONS.md),
[integration checklist](docs/HANDOFF.md), and
[GitHub setup](docs/GITHUB_SETUP.md).

## Known limits

This baseline is English-oriented, rule-based, and restricted to the reference
index. It does not detect avatar copying, phishing, financial solicitation,
identity-change histories, coordinated activity, role/affiliation semantics, or
ownership of custom domains. It does not infer identity intent from public data.
Full disclosure currently suppresses impersonation review even if other harm
signals exist; do not use this as a general scam detector. Person 2 should
experiment with narrowly justified exceptions and test their false positives.

The 16 designed examples verify expected software behavior. Passing them is
not empirical accuracy on unseen data. Reserve separate evaluation cases, group
splits by author DID, record disagreements, and report missing/error coverage.
Do not use current Bluesky labels as a complete ground truth. Final performance,
resource-use results, report, slides, and video remain team deliverables.

## File inventory

- `policy_proposal_labeler.py`: required assignment entry point and course API.
- `identity_labeler/models.py`: shared record, signal, detector, and output types.
- `identity_labeler/signals.py`: normalization and baseline evidence extraction.
- `identity_labeler/engine.py`: candidate evaluation and centralized policy.
- `identity_labeler/advanced.py`: Person 2's detector extension point.
- `identity_labeler/client.py`: public HTTP/optional SDK read-only retrieval.
- `identity_labeler/io.py`: snapshot/index/CSV parsing and validation.
- `identity_labeler/runner.py`: CLI, batch execution, timing, error records.
- `identity_labeler/__init__.py`: package description.
- `pylabel/__init__.py`, `pylabel/automated_labeler.py`: course import adapters.
- `collect_snapshots.py`: collection helper for Person 3.
- `build_eval_dataset.py`: generates the 156-case evaluation split, its snapshots and references.
- `annotation_tools.py`: blind annotation batches and inter-annotator agreement.
- `case_report.py`: per-case-type pass/fail and mismatch list for a predictions file.
- `data.csv`, `config/*.json`: fictional dev + test data and the protected index.
- `docs/ANNOTATION_GUIDELINES.md`: gold decision rules, annotation process, case list.
- `tests/test_dataset.py`: dataset integrity, split leakage and reproducibility checks.
- `tests/test_labeler.py`: network-independent regression tests.
- `requirements.txt`: baseline dependency statement.
- `docs/`: policy decisions, interface, integration, GitHub and report outline.
- `.gitignore`, `.github/workflows/tests.yml`: repository hygiene and CI.

Submit the required Python files, final `data.csv` and supporting inputs, README,
two-page report, slides/materials and approximately 10-minute video through
Gradescope, following the Fall 2026 assignment. GitHub is for collaboration;
it is not a replacement for the stated submission requirements.
