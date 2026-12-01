"""Optional, offline evidence for identity-risk review (not identity verification).

All signals are computed from the immutable snapshot. No network calls, model
probabilities, gold labels, or automatic enforcement are used.
"""

from datetime import datetime
import re

from .models import DetectionContext, Signal
from .signals import (
    _bio_clauses, _new_account_claim, _official_claim, _self_identity_claim,
    candidate_signals, compact, resembles,
)

# Compare only equal-format 64-bit hashes. A small Hamming radius is a
# conservative engineering starting point, not a calibrated image classifier.
HASH_RADIUS = 6
_HEX64 = re.compile(r"[0-9a-fA-F]{16}")
_REQUEST = re.compile(
    r"^(?:please\s+)?(?:send|share|reply\s+with|dm|message|provide|enter|submit)\b"
    r"(?:\s+(?:us|me|to us|to me|with))?\s+"
    r"(?:your|the)\s+(?:(?:email\s+and|app|account|wallet|recovery)\s+)?"
    r"(?:password|seed phrase|private key|recovery phrase|verification code|one.time code)\b"
)
# A destination word (account/address/wallet) is not a payment by itself.
# Require a monetary amount or explicit payment object before the destination.
_AMOUNT = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_MONEY = (
    rf"(?:[$€£]\s*{_AMOUNT}|{_AMOUNT}\s+(?:usd|eur|gbp|dollars?|euros?|pounds?|btc|eth|usdt)|"
    r"(?:(?:a|the|your)\s+)?(?:payments?|fees?|funds|money|crypto(?:currency)?))"
)
_PAYMENT = re.compile(
    r"^(?:please\s+)?(?:send|transfer|deposit|pay)\s+"
    rf"(?:us\s+|me\s+)?{_MONEY}\s+"
    r"(?:to (?:this|the|our|my) (?:wallet|address|account)|"
    r"(?:to|and) (?:receive|claim|get) (?:your |a |the )?(?:prize|reward|giveaway|refund))\b"
)
_NEGATIVE_CONTEXT = re.compile(
    r"\b(?:do not|don't|never|not|warning|beware|scam(?:mer)?s?|phishing|example|"
    r"report(?:ed|ing)?|asked|told|said|quote(?:d)?)\b"
)


def hash_distance(left: str, right: str) -> int | None:
    """Return Hamming distance for two valid 64-bit hex hashes, else unknown."""
    if not (_HEX64.fullmatch(left) and _HEX64.fullmatch(right)):
        return None
    return (int(left, 16) ^ int(right, 16)).bit_count()


def _timestamp(value: str) -> datetime | None:
    try:
        result = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return result if result.tzinfo is not None else None
    except ValueError:
        return None


def _changed_from_distinct_handle(context: DetectionContext) -> bool:
    """Observed rename context; not proof of deceptive intent or recency."""
    author, target = context.post.author, context.target.profile
    created, changed = _timestamp(author.created_at), _timestamp(author.handle_changed_at)
    if not created or not changed or changed <= created:
        return False
    current = compact(author.handle.split('.')[0])
    reference = compact(target.handle.split('.')[0])
    # Require a prior distinct handle, rather than a custom-domain migration
    # that preserves the same stem or a minor spelling correction.
    return bool(current and reference and any(
        old_stem and not resembles(old_stem, current, 0.8)
        and not resembles(old_stem, reference, 0.8)
        for old in author.previous_handles
        if (old_stem := compact(old.split('.')[0]))
    ))


def _sensitive_request(text: str) -> bool:
    """Recognize direct requests, not quoted warnings or third-person reports.

    Intentionally narrow English patterns. Generic fundraising, discussions of
    scams, and links alone do not count. Does not resolve destinations or intent.
    """
    # Use sentence boundaries, retaining the baseline's quote removal. A
    # warning anywhere in the message conservatively suppresses this heuristic.
    if _NEGATIVE_CONTEXT.search(text.casefold()):
        return False
    return any(_REQUEST.search(clause) or _PAYMENT.search(clause)
               for clause in _bio_clauses(text, preserve_decimals=True))


class AdvancedDetector:
    name = 'advanced_signals_v2'

    def __init__(self, *, image=True, history=True, post_context=True):
        self.image = image
        self.history = history
        self.post_context = post_context

    def detect(self, context: DetectionContext) -> list[Signal]:
        author, target = context.post.author, context.target.profile
        signals = []
        text_candidate = bool(candidate_signals(context))
        if self.image:
            distance = hash_distance(author.avatar_phash, target.avatar_phash)
            if distance is not None and distance <= HASH_RADIUS:
                signals.append(Signal('similar_avatar_phash', 'similarity',
                                      f'64-bit avatar hash distance {distance} <= {HASH_RADIUS}'))
        if self.history and text_candidate and _changed_from_distinct_handle(context):
            signals.append(Signal('distinct_previous_handle', 'context',
                                  'Recorded handle change from a distinct stem; intent unverified'))
        if self.post_context:
            # Explicit self-identification can corroborate an image-only candidate.
            if _self_identity_claim(context.post.text, target):
                signals.append(Signal('post_self_identity_claim', 'corroboration',
                                      'Post explicitly presents author as the reference identity'))
            # Generic claims and requests require textual identity resemblance:
            # reused stock imagery plus an unrelated request is not sufficient.
            if text_candidate and (_official_claim(context.post.text, target)
                                   or _new_account_claim(context.post.text, target)):
                signals.append(Signal('post_account_claim', 'corroboration',
                                      'Post makes a matching or generic official/replacement claim'))
            if text_candidate and _sensitive_request(context.post.text):
                signals.append(Signal('post_sensitive_request', 'corroboration',
                                      'Resembling author makes a direct credential or payment request'))
        return signals
