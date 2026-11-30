# Annotation guidelines (Person 3)

These rules define the gold `gold_decision` for the evaluation split (`split=test` in `data.csv`). They put our Assignment 2 policy into words a human can apply. They describe what the decision *should* be, not what the current code detects, so the baseline is expected to miss some cases.

## Decisions

- **needs_review**: the account presents itself as a protected identity *and* shows at least one presentation signal beyond name resemblance. Output label: `potential-impersonation`.
- **disclosure_needed**: the account resembles a protected identity and discloses an alternative identity (parody, fan, satire, tribute, archive) in only one of display name or bio. Output label: `disclosure-needed`.
- **allow**: everything else, including accounts that merely resemble or share a name.
- **insufficient_data**: we can't judge because the post or the author's handle or DID is missing. An empty display name alone isn't enough for this: if the handle and bio make the case clear, judge it.

## Decision steps (apply in order)

1. **Is it the protected account itself?** Its DID is in `config/protected_identities.json`. Then **allow**. An official sub-account on the organization's own domain (e.g. `cooking.dailyledger.example`) is also **allow**.
2. **Does it resemble a protected identity?** Look for a display name or handle that matches, varies (`-news`, `-official`, `✔`), uses look-alike characters (`rn`/`m`, `1`/`l`, Cyrillic letters, hidden zero-width characters), or uses the identity's alias. If not, **allow**. Mentioning, quoting or warning about the identity in the post text doesn't count.
3. **Disclosure.** Parody, fan, satire, tribute or archive in **both** name and bio means **allow**. In **only one**, it's **disclosure_needed**. Words like "fan" in an unrelated sense (e.g. "Bills fan") are not a disclosure, so judge the account on the other steps.
4. **Presentation signal beyond resemblance?** Any of these makes it **needs_review**: a copied bio, a copied avatar, a claim to be official / platform staff / "our new account", a recent rename into the identity (see `previous_handles`), or a request for money, passwords or seed phrases while posing as the identity.
5. Resemblance with none of the above is **allow**. Examples: a nurse named Maya Okafor, Global Wire Institute, a reporter who names her employer in the bio.

Scam content alone, from an account posing as nobody, is **allow**. This labeler is not a scam detector.

## Claim and disclosure clarifications

- A same-name author saying `Official account for my neighborhood chess club`
  is not thereby claiming to be the protected person. Explicitly named subjects
  must refer to the identity being evaluated, rather than another person or club.
  The current implementation retains bare `Official account` as corroboration
  when a name/handle candidate exists; this remains a review signal, not proof.
- Direct self-presentation such as `This is the real Alex Rivera`, `I am Alex
  Rivera`, `This is my new account`, or `We moved to this account` can support
  review for a resembling account. Quoting those words, denying them, or talking
  about someone else's new account is not the same claim.
- `Alex Rivera (Fan)` plus `An account run by fans of Alex Rivera. Not affiliated.`
  discloses in both fields and is **allow**. That same bio without a name marker
  is **disclosure_needed**. A hobby mention or a negated disclosure is neither.

See [signal refinements](SIGNAL_REFINEMENTS.md) for implemented wording, tests,
and limitations. The policy above is broader than the implemented detectors:
avatar copying, actual history changes and domain/affiliation verification are
still unimplemented. Existing disclosure priority is unchanged.

## Process (planned; completed annotations not present)

The shipped gold values are designed labels, not proof of completed independent
human annotation or unanimous adjudication. Preserve filled batches and the
adjudication log before reporting those steps as completed.

## Proposed team workflow

- Gold labels were designed case by case in `build_eval_dataset.py`. The `notes` column says what each case tests.
- `python3 annotation_tools.py make-batches` gives each teammate a blind batch: their own ~34 cases plus 20 overlap cases that all four label. Batches hide gold, case type and notes. Everyone annotates alone, without opening `data.csv`.
- `python3 annotation_tools.py merge` reports agreement with gold (Cohen's kappa per person) and among the four of us on the overlap set (Fleiss' kappa). It also lists every disagreement.
- Each disagreement is discussed. A gold label is final only with **unanimous** team agreement. A case we can't agree on is rewritten or removed, never kept ambiguous. We record what changed in `docs/POLICY_AND_ITERATIONS.md`.

## Case types in the evaluation split (156)

needs_review (56):
- `lookalike_handle_copied_bio` (10)
- `homoglyph_handle` (5)
- `homoglyph_display_name` (3)
- `moved_account_claim` (6)
- `copied_profile` (8)
- `identity_churn` (6)
- `scam_impersonation` (8)
- `fake_platform_support` (5)
- `invisible_char_name` (4)
- `empty_display_name_lookalike` (1)

disclosure_needed (9):
- `disclosure_bio_only` (5)
- `disclosure_name_only` (4)

allow (91):
- `genuine_reference` (16)
- `disclosed_parody` (10)
- `disclosed_fan` (8)
- `same_name_ordinary` (8)
- `affiliated_staff` (8)
- `official_subaccount` (4)
- `mentions_reference` (12)
- `similar_distinct_entity` (6)
- `unrelated_ordinary` (12)
- `scam_without_impersonation` (6)
- `empty_display_name_ordinary` (1)

Every identity, handle and post is fictional. Handles end in `.example` and DIDs start with `did:plc:eval`, so nothing points at a real account and no fabricated scam post is attributed to a real person or organization.
