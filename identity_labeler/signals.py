"""Conservative English-language baseline; thresholds are experimental."""

import re
import unicodedata
from difflib import SequenceMatcher

from .models import DetectionContext, Signal


def normalize(value: str) -> str:
    """NFKC/casefold and whitespace normalization, without transliteration."""
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def compact(value: str) -> str:
    return "".join(c for c in normalize(value) if c.isalnum())


DISCLOSURE = re.compile(r"\b(parody|satire|satirical|fan|fans|tribute|archive|best of)\b")
NEGATED_DISCLOSURE = re.compile(
    r"\b(?:not|never|no)\s+(?:(?:a|an|any)\s+)?"
    r"(?:parody|satire|satirical|fan|fans|tribute|archive)\b"
)


def has_disclosure(value: str) -> bool:
    """Recognize plain disclosures, excluding common direct negations.

    This is deliberately a baseline, not a general negation/context model.
    Ambiguous and multilingual language belongs in Person 2's experiments.
    """
    text = NEGATED_DISCLOSURE.sub("", normalize(value))
    return bool(DISCLOSURE.search(text))


def name_without_disclosure(value: str) -> str:
    value = DISCLOSURE.sub("", normalize(value))
    value = re.sub(r"\b(best of|account|unofficial)\b", "", value)
    return compact(value)


def resembles(left: str, right: str, threshold: float) -> bool:
    if not left or not right:
        return False
    if left == right:
        return True
    return min(len(left), len(right)) >= 6 and SequenceMatcher(
        None, left, right
    ).ratio() >= threshold


def candidate_signals(context: DetectionContext) -> list[Signal]:
    author, target = context.post.author, context.target.profile
    found = []
    if resembles(name_without_disclosure(author.display_name),
                 name_without_disclosure(target.display_name), 0.92):
        found.append(Signal("similar_name", "similarity", "Display names resemble"))
    # Compare the first handle label as candidate generation only. Custom-domain
    # ownership and verification cannot be inferred from spelling.
    if resembles(compact(author.handle.split(".")[0]),
                 compact(target.handle.split(".")[0]), 0.88):
        found.append(Signal("similar_handle", "similarity", "Handle stems resemble"))
    return found


class BaselineDetector:
    name = "baseline_identity_claims"

    def detect(self, context: DetectionContext) -> list[Signal]:
        author, target = context.post.author, context.target.profile
        bio = normalize(author.bio)
        signals = []
        # A disclosure of non-official status must not become an official claim.
        cleaned = re.sub(r"\b(?:not\s+(?:(?:an?|the)\s+)?|un)official\b", "", bio)
        if re.search(r"\bofficial\s+(?:account|page|profile)\b", cleaned):
            signals.append(Signal("official_claim", "corroboration",
                                  "Bio explicitly claims an official account"))
        if compact(author.handle.split(".")[0]) == compact(target.display_name) + "official":
            signals.append(Signal("official_handle_claim", "corroboration",
                                  "Handle presents the reference name as official"))
        target_bio = normalize(target.bio)
        if (len(target_bio) >= 40 and len(bio) >= 40
                and not has_disclosure(bio)
                and SequenceMatcher(None, bio, target_bio).ratio() >= 0.95):
            signals.append(Signal("copied_bio", "corroboration",
                                  "Long bio closely matches the reference bio"))
        return signals
