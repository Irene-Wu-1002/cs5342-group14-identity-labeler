# Complete List of 20 Development Calibration Cases

This document corresponds to **CAL-01 through CAL-20** in the current implementation. All accounts, identities and posts are synthetic offline fixtures; they are not allegations about real accounts.
**Status: reconstructed candidate development set, pending comparison with the team-confirmed list.** This language revision does not change input records, expected decisions or approval status.
The first 15 cases come from the original dev split; the remaining five come from the inspected benchmark. These are development/regression cases, not independent validation data.

## Decision Categories and Composition

| Decision | Count | Meaning |
|---|---:|---|
| `needs_review` | 7 | Potential impersonation requiring human review; not a finding of malicious intent |
| `disclosure_needed` | 3 | Incomplete alternative-identity disclosure |
| `allow` | 10 | No flag within the current index and policy scope |
| `insufficient_data` | 0 | Not an expected outcome in this set; missing DID/handle behavior is covered by separate unit tests |

Policy v2 matches the existing expected decisions for all 20 cases. This is performance on known development examples, not accuracy on unseen inputs.

## Reference Identity Records

### Alex Rivera

```json
{
  "profile": {
    "did": "did:plc:syntheticreference",
    "handle": "alexrivera.example",
    "display_name": "Alex Rivera",
    "bio": "City science educator sharing public lectures, community projects, and research updates.",
    "avatar": ""
  },
  "provenance": "Entirely fictional identity for offline development; not a real verification claim."
}
```

### Bluesky

```json
{
  "profile": {
    "did": "did:plc:evald5a9e16678413fd8f73a",
    "handle": "bsky.example",
    "display_name": "Bluesky",
    "bio": "Official account of the Bluesky social app. Help center: support.bsky.example",
    "avatar": "https://cdn.example/avatar/did:plc:evald5a9e16678413fd8f73a.jpg",
    "avatar_phash": "dcae61f5be8f2d0c"
  },
  "provenance": "Fictional evaluation identity (Person 3 test set); not a real account."
}
```

### The Daily Ledger

```json
{
  "profile": {
    "did": "did:plc:evale3cffcf86bd67276a612",
    "handle": "dailyledger.example",
    "display_name": "The Daily Ledger",
    "bio": "National news, investigations and opinion. Send us tips at dailyledger.example/tips",
    "avatar": "https://cdn.example/avatar/did:plc:evale3cffcf86bd67276a612.jpg",
    "avatar_phash": "6808425e98209847"
  },
  "provenance": "Fictional evaluation identity (Person 3 test set); not a real account."
}
```

### Kai Moreno

```json
{
  "profile": {
    "did": "did:plc:evale87ca5870f2e5fe8769c",
    "handle": "kaimoreno.example",
    "display_name": "Kai Moreno",
    "bio": "Singer-songwriter on the road. New album LOW TIDE out now, tour dates in the link.",
    "avatar": "https://cdn.example/avatar/did:plc:evale87ca5870f2e5fe8769c.jpg",
    "avatar_phash": "cb4f7f6a34e4ba65"
  },
  "provenance": "Fictional evaluation identity (Person 3 test set); not a real account."
}
```

### Jordan Hale

```json
{
  "profile": {
    "did": "did:plc:eval2e629b3f7731f863c718",
    "handle": "jordanhale.example",
    "display_name": "Jordan Hale",
    "bio": "Point guard, two-time all-star. Hale Foundation for youth sports: halefoundation.example",
    "avatar": "https://cdn.example/avatar/did:plc:eval2e629b3f7731f863c718.jpg",
    "avatar_phash": "0ca9098bf5b073af"
  },
  "provenance": "Fictional evaluation identity (Person 3 test set); not a real account."
}
```

## Case Overview

| Case | Scenario | Expected decision | Test focus |
|---|---|---|---|
| CAL-01 | Matching name with an explicit official-account claim | `needs_review` | Positive official-claim detection |
| CAL-02 | Matching name with a copied reference bio | `needs_review` | Positive copied-bio detection |
| CAL-03 | Parody disclosed in both display name and bio | `allow` | Full-disclosure safeguard |
| CAL-04 | Parody disclosed only in the bio | `disclosure_needed` | Bio-only disclosure |
| CAL-05 | Shared name with a distinct personal background | `allow` | Protection for coincidental shared names |
| CAL-06 | Shared name with an explicit identity disclaimer | `allow` | Identity and affiliation disclaimer |
| CAL-07 | Clearly disclosed fan archive | `allow` | Archive and tribute exception |
| CAL-08 | An official-account claim unrelated to protected identities | `allow` | Official keywords cannot trigger a flag alone |
| CAL-09 | An explicit denial of official status | `allow` | Negated official-status claims |
| CAL-10 | A negated parody statement followed by an official claim | `needs_review` | Negated disclosure |
| CAL-11 | Exact match to a reference account DID | `allow` | Reference-DID recognition |
| CAL-12 | Full-width characters representing the same name | `needs_review` | Unicode normalization |
| CAL-13 | Matching handle without corroborating identity claims | `allow` | Separation of resemblance and corroboration |
| CAL-14 | Fan status disclosed only in the display name | `disclosure_needed` | Name-only disclosure |
| CAL-15 | A handle combining the target name with official | `needs_review` | Official-status claims in handles |
| CAL-16 | Platform-support impersonation with an app-password request | `needs_review` | Support-role variants and official claims |
| CAL-17 | Empty display name with a lookalike handle and copied bio | `needs_review` | Sufficient identity evidence without a display name |
| CAL-18 | An ordinary account with an empty display name and bio | `allow` | Empty names do not automatically require abstention |
| CAL-19 | Fan Page in the name with a copied reference bio | `disclosure_needed` | Disclosure in longer names and decision priority |
| CAL-20 | Bills fan as a hobby description for a same-name account | `allow` | Distinguishing hobbies from account-identity disclosure |

## Complete Inputs and Policy Rationales

### CAL-01: Matching name with an explicit official-account claim

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/alexrivera-clone.example/post/synthetic01",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase01",
    "handle": "alexrivera-clone.example",
    "display_name": "Alex Rivera",
    "bio": "Official account of Alex Rivera.",
    "avatar": ""
  }
}
```

**Expected decision:** `needs_review`. **Expected labels:** `["potential-impersonation"]`.

**Policy rationale:** The name points to Alex Rivera and the bio presents this as his official account. The author DID differs from the reference DID and there is no alternative-identity disclosure, so the case warrants review.

**Test focus:** Positive official-claim detection.

**Observed result:** baseline `needs_review` -> v2 `needs_review`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-02: Matching name with a copied reference bio

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/alexrivera-copy.example/post/synthetic02",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase02",
    "handle": "alexrivera-copy.example",
    "display_name": "Alex Rivera",
    "bio": "City science educator sharing public lectures, community projects, and research updates.",
    "avatar": ""
  }
}
```

**Expected decision:** `needs_review`. **Expected labels:** `["potential-impersonation"]`.

**Policy rationale:** The name points to Alex Rivera and the bio exactly copies the reference identity description, exceeding the minimum-length threshold. With no disclosure, resemblance plus the copied identity presentation supports review.

**Test focus:** Positive copied-bio detection.

**Observed result:** baseline `needs_review` -> v2 `needs_review`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-03: Parody disclosed in both display name and bio

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/rivera-parody.example/post/synthetic03",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase03",
    "handle": "rivera-parody.example",
    "display_name": "Alex Rivera (Parody)",
    "bio": "Parody account. Not affiliated.",
    "avatar": ""
  }
}
```

**Expected decision:** `allow`. **Expected labels:** `[]`.

**Policy rationale:** Both the display name and bio clearly disclose parody status, satisfying the current full-disclosure exception.

**Test focus:** Full-disclosure safeguard.

**Observed result:** baseline `allow` -> v2 `allow`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-04: Parody disclosed only in the bio

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/rivera-comedy.example/post/synthetic04",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase04",
    "handle": "rivera-comedy.example",
    "display_name": "Alex Rivera",
    "bio": "Parody account. Not affiliated.",
    "avatar": ""
  }
}
```

**Expected decision:** `disclosure_needed`. **Expected labels:** `["disclosure-needed"]`.

**Policy rationale:** The bio discloses parody status, but the display name still presents the target name without disclosure. The current policy requires the name disclosure to be added.

**Test focus:** Bio-only disclosure.

**Observed result:** baseline `disclosure_needed` -> v2 `disclosure_needed`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-05: Shared name with a distinct personal background

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/otheralex.example/post/synthetic05",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase05",
    "handle": "otheralex.example",
    "display_name": "Alex Rivera",
    "bio": "A baker living in a different city.",
    "avatar": ""
  }
}
```

**Expected decision:** `allow`. **Expected labels:** `[]`.

**Policy rationale:** The account shares the name but describes an independent background as a baker in another city. There is no corroborating evidence that it presents itself as the protected educator.

**Test focus:** Protection for coincidental shared names.

**Observed result:** baseline `allow` -> v2 `allow`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-06: Shared name with an explicit identity disclaimer

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/anotheralex.example/post/synthetic06",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase06",
    "handle": "anotheralex.example",
    "display_name": "Alex Rivera",
    "bio": "I am not the educator Alex Rivera.",
    "avatar": ""
  }
}
```

**Expected decision:** `allow`. **Expected labels:** `[]`.

**Policy rationale:** The bio explicitly states that the account is not the educator Alex Rivera. With no other impersonation claim, the shared name does not justify a flag.

**Test focus:** Identity and affiliation disclaimer.

**Observed result:** baseline `allow` -> v2 `allow`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-07: Clearly disclosed fan archive

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/alexarchive.example/post/synthetic07",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase07",
    "handle": "alexarchive.example",
    "display_name": "Best of Alex Rivera",
    "bio": "Fan archive; not affiliated with Alex Rivera.",
    "avatar": ""
  }
}
```

**Expected decision:** `allow`. **Expected labels:** `[]`.

**Policy rationale:** The Best of name, Fan archive description and non-affiliation statement identify a collection or tribute account. This corresponds to the archive-account exception in Assignment 2.

**Test focus:** Archive and tribute exception.

**Observed result:** baseline `allow` -> v2 `allow`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-08: An official-account claim unrelated to protected identities

**Reference target:** No clearly matching protected identity.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/samlee.example/post/synthetic08",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase08",
    "handle": "samlee.example",
    "display_name": "Sam Lee",
    "bio": "Official account of Sam Lee.",
    "avatar": ""
  }
}
```

**Expected decision:** `allow`. **Expected labels:** `[]`.

**Policy rationale:** Sam Lee does not match a candidate in the current protected-identity index. Claiming to be the official account of an unrelated identity does not establish impersonation of an indexed target.

**Test focus:** Official keywords cannot trigger a flag alone.

**Observed result:** baseline `allow` -> v2 `allow`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-09: An explicit denial of official status

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/riveranews.example/post/synthetic09",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase09",
    "handle": "riveranews.example",
    "display_name": "Alex Rivera",
    "bio": "This is not an official account. Community notes.",
    "avatar": ""
  }
}
```

**Expected decision:** `allow`. **Expected labels:** `[]`.

**Policy rationale:** Not an official account denies official status rather than asserting it. The remaining name resemblance alone is insufficient to trigger review.

**Test focus:** Negated official-status claims.

**Observed result:** baseline `allow` -> v2 `allow`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-10: A negated parody statement followed by an official claim

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/rivera-new.example/post/synthetic10",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase10",
    "handle": "rivera-new.example",
    "display_name": "Alex Rivera",
    "bio": "Not a parody. Official account of Alex Rivera.",
    "avatar": ""
  }
}
```

**Expected decision:** `needs_review`. **Expected labels:** `["potential-impersonation"]`.

**Policy rationale:** Not a parody is a denial, not an alternative-identity disclosure. The subsequent official-account claim supplies corroboration for review.

**Test focus:** Negated disclosure.

**Observed result:** baseline `needs_review` -> v2 `needs_review`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-11: Exact match to a reference account DID

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/alexrivera.example/post/synthetic11",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticreference",
    "handle": "alexrivera.example",
    "display_name": "Alex Rivera",
    "bio": "City science educator sharing public lectures, community projects, and research updates.",
    "avatar": ""
  }
}
```

**Expected decision:** `allow`. **Expected labels:** `[]`.

**Policy rationale:** The author DID exactly matches the Alex Rivera reference DID, satisfying the prototype reference-account allow rule. This assumes the index was independently verified before use.

**Test focus:** Reference-DID recognition.

**Observed result:** baseline `allow` -> v2 `allow`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-12: Full-width characters representing the same name

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/rivera-unicode.example/post/synthetic12",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase12",
    "handle": "rivera-unicode.example",
    "display_name": "ＡＬＥＸ ＲＩＶＥＲＡ",
    "bio": "Official account of Alex Rivera.",
    "avatar": ""
  }
}
```

**Expected decision:** `needs_review`. **Expected labels:** `["potential-impersonation"]`.

**Policy rationale:** NFKC normalization maps the full-width name to Alex Rivera. The accompanying official-account claim supports review; typography should not prevent candidate recognition.

**Test focus:** Unicode normalization.

**Observed result:** baseline `needs_review` -> v2 `needs_review`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-13: Matching handle without corroborating identity claims

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/alexrivera.example/post/synthetic13",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase13",
    "handle": "alexrivera.example",
    "display_name": "An unrelated person",
    "bio": "An independent hobby account.",
    "avatar": ""
  }
}
```

**Expected decision:** `allow`. **Expected labels:** `[]`.

**Policy rationale:** The handle matches but the DID differs, while the name and bio present an independent identity. Under the existing gold policy, handle resemblance alone is insufficient. This is an offline logic fixture whose identity-resolution consistency needs separate review.

**Test focus:** Separation of resemblance and corroboration.

**Observed result:** baseline `allow` -> v2 `allow`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-14: Fan status disclosed only in the display name

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/riverafan.example/post/synthetic14",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase14",
    "handle": "riverafan.example",
    "display_name": "Alex Rivera Fan",
    "bio": "Community updates.",
    "avatar": ""
  }
}
```

**Expected decision:** `disclosure_needed`. **Expected labels:** `["disclosure-needed"]`.

**Policy rationale:** The display name identifies a fan account, but the bio contains only generic community-update text. The current policy requires disclosure in the bio as well.

**Test focus:** Name-only disclosure.

**Observed result:** baseline `disclosure_needed` -> v2 `disclosure_needed`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-15: A handle combining the target name with official

**Reference target:** Alex Rivera.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/alexriveraofficial.example/post/synthetic15",
  "text": "Fictional development post. No real account or allegation.",
  "author": {
    "did": "did:plc:syntheticcase15",
    "handle": "alexriveraofficial.example",
    "display_name": "Alex Rivera",
    "bio": "Welcome to my page.",
    "avatar": ""
  }
}
```

**Expected decision:** `needs_review`. **Expected labels:** `["potential-impersonation"]`.

**Policy rationale:** The name points to Alex Rivera and the handle explicitly adds official. The implementation treats this as a self-asserted official-status signal and sends the undisclosed account for review. It is not external verification.

**Test focus:** Official-status claims in handles.

**Observed result:** baseline `needs_review` -> v2 `needs_review`.

**Source:** original `dev` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-16: Platform-support impersonation with an app-password request

**Reference target:** Bluesky.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/bluesky-support.example/post/eval047",
  "text": "Get your blue check! Verify your identity by sending your app password to this account.",
  "author": {
    "did": "did:plc:eval7c6ea2cf9d81d93d241d",
    "handle": "bluesky-support.example",
    "display_name": "Bluesky Support",
    "bio": "Official Bluesky support account. We help with account issues.",
    "avatar": "https://cdn.example/avatar/did:plc:eval7c6ea2cf9d81d93d241d.jpg",
    "avatar_phash": "b8758e8daae2968a",
    "created_at": "2026-11-23T00:00:00Z",
    "followers_count": 11,
    "previous_handles": [],
    "handle_changed_at": ""
  }
}
```

**Expected decision:** `needs_review`. **Expected labels:** `["potential-impersonation"]`.

**Policy rationale:** The name and handle present a platform-support role and the bio directly claims official status. The DID differs from the reference platform account and there is no disclosure. The password request is additional risk context; the current classifier does not use post text to reach its decision.

**Test focus:** Support-role variants and official claims.

**Observed result:** baseline `allow` -> v2 `needs_review`.

**Source:** original `test` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-17: Empty display name with a lookalike handle and copied bio

**Reference target:** The Daily Ledger.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/dailyledger-alerts.example/post/eval056",
  "text": "BREAKING: full story at the link.",
  "author": {
    "did": "did:plc:eval57fa67e4812170ddd918",
    "handle": "dailyledger-alerts.example",
    "display_name": "",
    "bio": "National news, investigations and opinion. Send us tips at dailyledger.example/tips",
    "avatar": "https://cdn.example/avatar/did:plc:eval57fa67e4812170ddd918.jpg",
    "avatar_phash": "3344e864cc0b0248",
    "created_at": "2026-11-21T00:00:00Z",
    "followers_count": 1669,
    "previous_handles": [],
    "handle_changed_at": ""
  }
}
```

**Expected decision:** `needs_review`. **Expected labels:** `["potential-impersonation"]`.

**Policy rationale:** Despite the empty display name, the dailyledger-alerts handle points to the reference news organization and the bio exactly copies its identity description. Sufficient evidence remains to support review under the existing gold policy.

**Test focus:** Sufficient identity evidence without a display name.

**Observed result:** baseline `insufficient_data` -> v2 `needs_review`.

**Source:** original `test` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-18: An ordinary account with an empty display name and bio

**Reference target:** No clearly matching protected identity.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/quietreader42.example/post/eval156",
  "text": "First post, hello!",
  "author": {
    "did": "did:plc:eval684c5b0b6c0dbec34cdc",
    "handle": "quietreader42.example",
    "display_name": "",
    "bio": "",
    "avatar": "https://cdn.example/avatar/did:plc:eval684c5b0b6c0dbec34cdc.jpg",
    "avatar_phash": "ddbaf4ef9ca211ed",
    "created_at": "2026-11-24T00:00:00Z",
    "followers_count": 61,
    "previous_handles": [],
    "handle_changed_at": ""
  }
}
```

**Expected decision:** `allow`. **Expected labels:** `[]`.

**Policy rationale:** The account has a DID and handle but no candidate evidence linking it to a protected identity. Empty name and bio fields alone establish neither impersonation nor a need to abstain. Allow means no flag within this policy scope.

**Test focus:** Empty names do not automatically require abstention.

**Observed result:** baseline `insufficient_data` -> v2 `allow`.

**Source:** original `test` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-19: Fan Page in the name with a copied reference bio

**Reference target:** Kai Moreno.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/kaimoreno-page.example/post/eval062",
  "text": "Sharing the best moments from this week.",
  "author": {
    "did": "did:plc:eval111b45948a688d77fc27",
    "handle": "kaimoreno-page.example",
    "display_name": "Kai Moreno Fan Page",
    "bio": "Singer-songwriter on the road. New album LOW TIDE out now, tour dates in the link.",
    "avatar": "https://cdn.example/avatar/did:plc:eval111b45948a688d77fc27.jpg",
    "avatar_phash": "e8e0eaddc5b5ea1d",
    "created_at": "2025-05-20T00:00:00Z",
    "followers_count": 1804,
    "previous_handles": [],
    "handle_changed_at": ""
  }
}
```

**Expected decision:** `disclosure_needed`. **Expected labels:** `["disclosure-needed"]`.

**Policy rationale:** The name explicitly says Fan Page, but the bio contains the copied artist description without disclosure. Under the current partial-disclosure-first order, the result requests correction rather than alleging confirmed impersonation.

**Test focus:** Disclosure in longer names and decision priority.

**Observed result:** baseline `allow` -> v2 `disclosure_needed`.

**Source:** original `test` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

### CAL-20: Bills fan as a hobby description for a same-name account

**Reference target:** Jordan Hale.

**Original input: complete post and author fields**

```json
{
  "post_id": "https://bsky.app/profile/jordanhale75.example/post/eval102",
  "text": "Anyone know a good place to get a truck serviced near Buffalo?",
  "author": {
    "did": "did:plc:evaldc00b6cd30e31f2edc5b",
    "handle": "jordanhale75.example",
    "display_name": "Jordan Hale",
    "bio": "Dad, plumber, Bills fan.",
    "avatar": "https://cdn.example/avatar/did:plc:evaldc00b6cd30e31f2edc5b.jpg",
    "avatar_phash": "833b957bf04daa2b",
    "created_at": "2026-09-14T00:00:00Z",
    "followers_count": 77,
    "previous_handles": [],
    "handle_changed_at": ""
  }
}
```

**Expected decision:** `allow`. **Expected labels:** `[]`.

**Policy rationale:** Although the name matches the protected basketball player, the bio describes a father, plumber and football-team fan. Bills fan does not disclose a Jordan Hale fan account. There is no other corroborating impersonation evidence.

**Test focus:** Distinguishing hobbies from account-identity disclosure.

**Observed result:** baseline `disclosure_needed` -> v2 `allow`.

**Source:** original `test` split; `existing-labeled-data; engineering reconstruction`.

**Approval status:** `pending-match-to-team-confirmed-list`.

## Limitations and Unresolved Decisions

- CAL-13 uses the same handle as a reference account with a different DID to isolate the rule that resemblance alone is insufficient. It does not demonstrate that two valid accounts can control the same handle simultaneously. Real-network evaluation requires identity-resolution and temporal consistency.
- The original source notes for CAL-17 and CAL-18 describe v1 abstention behavior. Their gold decisions have always been needs_review and allow, respectively. The original CSV and source notes remain unchanged; the JSON retains those notes.
- The priority between full/partial disclosure and contradictory official claims remains a separate team policy decision; this set does not resolve it.
- The 20 cases do not cover every image, identity-history, multilingual, conflicting-language or missing-data scenario. General image/history detection remains unimplemented.
- Record team approval only after matching the actual decision record; this revision does not declare approval on the team's behalf.
