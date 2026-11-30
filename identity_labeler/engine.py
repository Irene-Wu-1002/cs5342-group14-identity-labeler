"""Policy decisions are centralized so plugins cannot silently bypass safeguards."""

from .models import Decision, DetectionContext, Detector, PairResult, Post, ReferenceIdentity, Signal
from .signals import BaselineDetector, candidate_signals, has_disclosure

LABELS = {
    "needs_review": ("potential-impersonation",),
    "disclosure_needed": ("disclosure-needed",),
}


class PolicyEngine:
    def __init__(self, references: list[ReferenceIdentity],
                 detectors: list[Detector] | None = None):
        if not references:
            raise ValueError("Protected identity index must not be empty")
        self.references = tuple(references)
        self.detectors = tuple(detectors if detectors is not None else [BaselineDetector()])

    def evaluate(self, post: Post) -> Decision:
        author = post.author
        if not author.did.strip() or not author.handle.strip():
            return Decision(post.post_id, author.did, "insufficient_data", (),
                            ("missing_author_identity_fields",))
        # Only DIDs in the curated index are trusted, never a claimed badge or
        # custom-domain handle on an arbitrary account.
        if author.did in {r.profile.did for r in self.references}:
            return Decision(post.post_id, author.did, "allow", (), ("reference_identity",))
        pairs = []
        for target in self.references:
            context = DetectionContext(post, target)
            base = candidate_signals(context)
            # All plugins run on all pairs, permitting image-based candidates.
            extras = []
            for detector in self.detectors:
                evidence = detector.detect(context)
                for signal in evidence:
                    if not isinstance(signal, Signal) or not signal.code or not signal.detail:
                        raise ValueError(f"Invalid signal from {detector.name}")
                    if signal.kind not in {"similarity", "corroboration", "context"}:
                        raise ValueError(f"Invalid signal kind from {detector.name}")
                extras.extend(evidence)
            signals = base + extras
            if not any(s.kind == "similarity" for s in signals):
                continue
            pairs.append(self._decide_pair(context, signals))
        if not pairs:
            return Decision(post.post_id, author.did, "allow", (), ("no_index_candidate",))
        priority = {"allow": 0, "disclosure_needed": 1, "needs_review": 2}
        strongest = max(pairs, key=lambda p: priority[p.decision])
        reasons = tuple(sorted({r for p in pairs if p.decision == strongest.decision
                                for r in p.reasons}))
        return Decision(post.post_id, author.did, strongest.decision,
                        LABELS.get(strongest.decision, ()), reasons, tuple(pairs))

    @staticmethod
    def _decide_pair(context: DetectionContext, signals: list) -> PairResult:
        author = context.post.author
        in_name = has_disclosure(author.display_name, field="name")
        in_bio = has_disclosure(author.bio, field="bio")
        corroboration = any(s.kind == "corroboration" for s in signals)
        # Full disclosure suppresses baseline similarity/copying flags. This is
        # not immunity from scams: scam detection is outside today's baseline.
        if in_name and in_bio:
            decision, reasons = "allow", ("disclosed_alternative_identity",)
        elif in_name or in_bio:
            decision, reasons = "disclosure_needed", ("partial_disclosure",)
        elif corroboration:
            decision, reasons = "needs_review", ("similarity_with_corroboration",)
        else:
            decision, reasons = "allow", ("similarity_alone_not_violation",)
        return PairResult(context.target.profile.did, decision, reasons, tuple(signals))
