"""Shared, immutable contracts for retrieval, detectors, and evaluation."""

from dataclasses import asdict, dataclass
from typing import Protocol


@dataclass(frozen=True)
class Profile:
    did: str
    handle: str
    display_name: str
    bio: str
    avatar: str = ""
    avatar_phash: str = ""
    created_at: str = ""
    followers_count: int | None = None
    previous_handles: tuple[str, ...] = ()
    handle_changed_at: str = ""


@dataclass(frozen=True)
class Post:
    post_id: str
    text: str
    author: Profile


@dataclass(frozen=True)
class ReferenceIdentity:
    profile: Profile
    provenance: str


@dataclass(frozen=True)
class Signal:
    """Evidence, never a probability or a final policy decision.

    kind='similarity' generates a candidate; kind='corroboration' can support
    review; kind='context' supplies non-decisive explanatory information.
    Detectors must justify independence from simple name/handle resemblance.
    """

    code: str
    kind: str
    detail: str


@dataclass(frozen=True)
class DetectionContext:
    post: Post
    target: ReferenceIdentity


class Detector(Protocol):
    name: str

    def detect(self, context: DetectionContext) -> list[Signal]:
        """Return evidence for one candidate-target pair; do not emit labels."""
        ...


@dataclass(frozen=True)
class PairResult:
    target_did: str
    decision: str
    reasons: tuple[str, ...]
    signals: tuple[Signal, ...]


@dataclass(frozen=True)
class Decision:
    post_id: str
    author_did: str
    decision: str
    labels: tuple[str, ...]
    reasons: tuple[str, ...]
    pairs: tuple[PairResult, ...] = ()

    def to_dict(self) -> dict:
        return asdict(self)
