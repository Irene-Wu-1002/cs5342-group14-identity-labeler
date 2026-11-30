"""Policy-v2 English heuristics; similarity and identity claims stay separate.

Thresholds are engineering choices, not probabilities. The finite role words
and confusable map need independent language audits before deployment.
"""

import re
import unicodedata
from difflib import SequenceMatcher

from .models import DetectionContext, Signal


def normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def compact(value: str) -> str:
    return "".join(c for c in normalize(value) if c.isalnum())


# Used only for candidate generation; never proof of deception.
CONFUSABLES = str.maketrans({"а": "a", "е": "e", "о": "o", "р": "p", "с": "c",
                           "х": "x", "у": "y", "і": "i", "ј": "j", "к": "k", "м": "m", "т": "t"})
DISCLOSURE = re.compile(r"\b(parody|satire|satirical|fan|fans|tribute|archive|best of)\b")
NEGATED_DISCLOSURE = re.compile(
    r"\b(?:not|never|no)\s+(?:(?:a|an|any)\s+)?"
    r"(?:parody|satire|satirical|fan|fans|tribute|archive|best of)\b"
)
ROLES = {"official", "account", "page", "profile", "news", "support", "safety", "team",
         "verification", "verified", "backup", "updates", "music", "books", "author",
         "hq", "real", "alerts", "fan", "fans", "club", "parody", "satire", "satirical",
         "tribute", "archive", "unofficial", "breaking"}


def _unquoted(value: str) -> str:
    # Remove quoted phrases; preserve apostrophes inside names/contractions.
    text = re.sub(r'"[^"\n]*"|“[^”\n]*”|‘[^’\n]*’', " ", normalize(value))
    return re.sub(r"(?<!\w)'[^'\n]+'(?!\w)", " ", text)


def has_disclosure(value: str, *, field: str = "bio") -> bool:
    """Recognize account self-description, not a bare hobby keyword.

    Names allow edge/bracket markers. Bios require presentation at a clause
    boundary. This is bounded English parsing, not general language reasoning.
    """
    text = NEGATED_DISCLOSURE.sub(" ", _unquoted(value))
    if field == "name":
        marker = r"(?:parody|satire|satirical|fan|fans|tribute|archive)"
        return bool(
            re.search(rf"[\[(]\s*{marker}(?:\s+(?:account|page|club|archive))?\s*[\])]", text)
            or re.search(rf"\b{marker}(?:\s+(?:account|page|club|archive))?\s*$", text)
            or re.match(rf"^(?:{marker}\s*[:|-]|best\s+of\b)", text)
            or re.search(r"[-|:]\s*fan\s+(?:recipes|art|updates|highlights)\s*$", text)
        )
    if field != "bio":
        raise ValueError("Disclosure field must be name or bio")
    prefix = (r"(?:(?:this|my|our)\s+(?:account\s+)?(?:is\s+)?|"
              r"(?:i\s+am|i'm|we\s+are|we're)\s+)?"
              r"(?:(?:a|an|the)\s+)?(?:unofficial\s+)?")
    presentation = (r"(?:parody|satire|satirical|fan|fans|tribute|archive)"
                    r"\s+(?:account|page|profile|club|archive)\b")
    for clause in re.split(r"[.!?;\n]+", text):
        if re.match(rf"^{prefix}(?:{presentation}|parody\s+of\b|satire\s+of\b)", clause.strip()):
            return True
        if re.match(r"^(?:run|managed)\s+by\s+fans\b", clause.strip()):
            return True
    return False


def name_without_disclosure(value: str) -> str:
    # Retained as a public helper for integrations with the original baseline.
    text = DISCLOSURE.sub("", normalize(value))
    text = re.sub(r"\b(best of|account|unofficial)\b", "", text)
    return compact(text)


def resembles(left: str, right: str, threshold: float) -> bool:
    if not left or not right:
        return False
    return left == right or (min(len(left), len(right)) >= 6 and
                             SequenceMatcher(None, left, right).ratio() >= threshold)


def _name_forms(value: str) -> set[str]:
    text = normalize(value).translate(CONFUSABLES)
    text = re.sub(r"\bbest\s+of\b", " ", text)
    tokens = re.findall(r"[^\W_]+", text, flags=re.UNICODE)
    forms = {compact(text)}
    # Strip only explicit edge roles/titles, not arbitrary substrings in names.
    while tokens and (tokens[0] in ROLES or tokens[0] in {"the", "dr", "doctor", "chef"}):
        tokens.pop(0)
    while tokens and tokens[-1] in ROLES:
        tokens.pop()
    if tokens:
        forms.add("".join(tokens))
    return forms - {""}


def _handle_forms(handle: str) -> set[str]:
    text = normalize(handle.split(".")[0]).translate(CONFUSABLES)
    tokens = re.split(r"[-_]+", text)
    forms = {compact(text)}
    while tokens and re.sub(r"\d+$", "", tokens[0]) in ROLES:
        tokens.pop(0)
    while tokens and re.sub(r"\d+$", "", tokens[-1]) in ROLES:
        tokens.pop()
    if tokens:
        forms.add(compact("".join(tokens)))
    for form in tuple(forms):
        for role in ROLES:
            match = re.fullmatch(rf"(.{{6,}}){role}\d*", form)
            if match:
                forms.add(match[1])
    return forms - {""}


def candidate_signals(context: DetectionContext) -> list[Signal]:
    author, target = context.post.author, context.target.profile
    found = []
    if any(resembles(a, b, 0.92) for a in _name_forms(author.display_name)
           for b in _name_forms(target.display_name)):
        found.append(Signal("similar_name", "similarity",
                            "Names resemble after explicit title/role normalization"))
    if any(resembles(a, b, 0.88) for a in _handle_forms(author.handle)
           for b in _handle_forms(target.handle)):
        found.append(Signal("similar_handle", "similarity",
                            "Handle stems resemble after explicit role normalization"))
    return found


def _official_claim(value: str) -> bool:
    start = (r"^(?:(?:this|my|our)\s+(?:is\s+)?|(?:i\s+am|i'm|we\s+are|we're)\s+)?"
             r"(?:(?:the|an?|only)\s+){0,2}official\b")
    for clause in re.split(r"[.!?;\n]+", _unquoted(value)):
        clause = clause.strip()
        if re.match(start, clause) and re.search(
                r"\bofficial\s+(?:[\w'-]+\s+){0,5}(?:account|page|profile)\b", clause):
            return True
    return False


class BaselineDetector:
    name = "identity_claims_v2"

    def detect(self, context: DetectionContext) -> list[Signal]:
        author, target = context.post.author, context.target.profile
        bio = normalize(author.bio)
        signals = []
        if _official_claim(author.bio):
            signals.append(Signal("official_claim", "corroboration",
                                  "Bio presents this as an official account/page/profile"))
        handle = compact(author.handle.split(".")[0])
        if any(handle == name + "official" for name in _name_forms(target.display_name)):
            signals.append(Signal("official_handle_claim", "corroboration",
                                  "Handle presents the reference name as official"))
        target_bio = normalize(target.bio)
        if (len(target_bio) >= 40 and len(bio) >= 40
                and not has_disclosure(author.bio)
                and SequenceMatcher(None, bio, target_bio).ratio() >= 0.95):
            signals.append(Signal("copied_bio", "corroboration",
                                  "Long bio closely matches the reference bio"))
        return signals
