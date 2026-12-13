import re
import unicodedata

LABELS = ("Confirmed", "Unclear")
CATEGORIES = ("deliverable", "feature", "constraint", "date", "responsibility")


def _char_pattern(ch):
    # Straight and curly quotes count as the same character.
    if ch in "'\u2019\u2018":
        return "['\u2019\u2018]"
    if ch in '"\u201c\u201d':
        return '["\u201c\u201d]'
    return re.escape(ch)



# Characters that belong inside a word: letters, digits, underscore, combining
# marks (for example Hindi vowel signs) and zero-width joiners. Without the
# marks, a quote could stop in the middle of a Hindi word and still verify.
_MARKS = "".join(
    chr(c) for c in range(0x0300, 0x2000)
    if unicodedata.category(chr(c)).startswith("M")
)
_WORD = "[\\w" + re.escape(_MARKS) + "\u200c\u200d]"


def _is_word_char(ch):
    return (
        ch.isalnum()
        or ch == "_"
        or unicodedata.category(ch).startswith("M")
        or ch in "\u200c\u200d"
    )


def find_quote(text, quote):
    """Return (start, end) of an exact quote inside the request, or None.

    Ignores capitalization and repeated whitespace, but prevents
    matching a quote that is only part of a larger word.
    """
    if not isinstance(text, str) or not isinstance(quote, str):
        return None

    quote = unicodedata.normalize("NFC", quote).strip()
    words = quote.split()

    if not words:
        return None

    pattern = r"\s+".join(
        "".join(_char_pattern(c) for c in word)
        for word in words
    )

    # Prevent partial-word matches.
    if _is_word_char(quote[0]):
        pattern = f"(?<!{_WORD})" + pattern

    if _is_word_char(quote[-1]):
        pattern += f"(?!{_WORD})"

    match = re.search(pattern, text, re.IGNORECASE)

    if not match:
        return None

    return match.start(), match.end()



# A client can ask for something that rules out other requests, for example
# "zero backend" together with chat, payments or analytics. The AI sometimes
# marks such an exclusion as Confirmed. Code catches this known pattern.
_NO_BACKEND = re.compile(
    r"\b(?:zero|no|without|bina)\s+(?:a\s+)?(?:back[\s-]?end|server|database|db)\b",
    re.IGNORECASE,
)
_NEEDS_BACKEND = re.compile(
    r"\b(?:chat|payments?|login|log in|sign[\s-]?in|sign[\s-]?up|accounts?|admin|"
    r"analytics|dashboard|database|real[\s-]?time|bookings?|orders?|checkout|"
    r"recommendations?|notifications?|uploads?)\b",
    re.IGNORECASE,
)


def _flag_backend_conflict(text, point, valid_decision_ids):
    if point["label"] != "Confirmed" or not _NO_BACKEND.search(point["quote"]):
        return
    others = text[:point["start"]] + " " + text[point["end"]:]
    if not _NEEDS_BACKEND.search(others):
        return
    point["label"] = "Unclear"
    point["reason"] = "Conflicts with other requests that need a backend"
    for decision_id in ("auth_backend", "backend_admin"):
        if decision_id in valid_decision_ids:
            point["decisionId"] = decision_id
            break


def verify_points(text, data, valid_decision_ids):
    """Check the AI output. Returns (good_points, error_messages)."""
    good, errors = [], []
    points = data.get("points") if isinstance(data, dict) else None
    if not isinstance(points, list):
        return [], ["The answer must be an object with a list called points."]

    for p in points:
        if not isinstance(p, dict):
            errors.append("Each point must be an object.")
            continue
        label = p.get("label")
        category = p.get("category")
        quote = p.get("quote")
        if label not in LABELS:
            errors.append(f"Bad label {label!r}; use Confirmed or Unclear.")
            continue
        if category not in CATEGORIES:
            errors.append(f"Bad category {category!r}.")
            continue
        span = find_quote(text, quote)
        if span is None:
            errors.append(f'This quote is not in the request: "{quote}"')
            continue
        start, end = span
        decision_id = p.get("decisionId")
        if decision_id not in valid_decision_ids:
            decision_id = None
        good.append({
            "label": label,
            "category": category,
            "point": str(p.get("point") or quote).strip(),
            "quote": text[start:end],   # the exact words from the request
            "start": start,
            "end": end,
            "reason": (p.get("reason") or None) if label == "Unclear" else None,
            "question": None,
            "priority": None,
            "decisionId": decision_id,
        })
    for point in good:
        _flag_backend_conflict(text, point, valid_decision_ids)
    return good, errors