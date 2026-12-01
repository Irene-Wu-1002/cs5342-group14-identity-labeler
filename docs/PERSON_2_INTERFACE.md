# Person 2: detector interface

The detector in `identity_labeler/advanced.py` is implemented and opt-in via
`--advanced`. See [Person 2 evidence](PERSON2_ADVANCED.md). Preserve the public
constructor and `moderate_post(url) -> list[str]` signatures. The illustrative
stub below describes the extension contract, not the current code.

```python
from .models import DetectionContext, Signal

class AdvancedDetector:
    name = "advanced_signals_v1"

    def detect(self, context: DetectionContext) -> list[Signal]:
        author = context.post.author
        target = context.target.profile
        # Run a documented detector here; return only actual measured evidence.
        return []
```

Inputs are frozen dataclasses. `DetectionContext` contains `post` and `target`.
The post contains `post_id`, `text`, and `author`. The target contains a reference
`profile` plus `provenance`. A profile contains `did`, `handle`, `display_name`,
`bio`, optional `avatar` URL, and v2's optional `avatar_phash`, `created_at`,
`followers_count`, immutable `previous_handles` tuple and `handle_changed_at`.
The loader retains these values; retaining them does not implement detection. Gold annotations are unavailable to detectors.

The baseline already supplies `official_claim`, `official_handle_claim`,
`copied_bio`, `self_identity_claim` and `new_account_claim`. Explicit subjects
are evaluated against each target separately. A new-account bio claim is not
verified history evidence; do not count the same wording twice as independent
signals. See [signal refinements](SIGNAL_REFINEMENTS.md) for supported patterns.

Each `Signal` has a unique descriptive `code`, `kind`, and human-readable `detail`.
Kinds:

- `similarity`: candidate generation, e.g. avatar resemblance. Name, handle, and
  avatar similarity must not be relabeled as independent proof of deception.
- `corroboration`: evidence supporting a review decision beyond resemblance.
  Explain the mechanism and false-positive risk in the iteration log.
- `context`: descriptive evidence which does not change today's decision.

Detectors run on every non-reference author/target pair. For large indexes this
is linear in the number of references per post; optimize candidate retrieval
only after measuring it. Network image/model calls should be bounded, cached,
and counted in a documented experiment. The default reader's network counter
does not include calls a plugin makes itself.

The engine requires at least one similarity signal AND independent corroboration
before review. It handles partial/full disclosure centrally. Complete disclosure
currently wins over corroboration; detecting scams despite disclosure requires an
explicit, reviewed policy change in `engine.py`, with regression cases. Merely
returning a `context` signal cannot override the engine. Discuss any new decision
or safeguard with Person 1 before changing this contract.

A plugin may raise an exception rather than pretending missing evidence is clean.
The batch runner records the whole post as `error`; it does not silently ignore
a failed advanced detector. Keep plugins read-only and do not publish labels.

Integration: add focused false-positive/false-negative tests, run the existing
suite, and give Person 4 baseline-vs-advanced predictions on the same frozen
dataset. Keep tuning data separate from final held-out evaluation data.
