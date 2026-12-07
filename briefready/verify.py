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


def find_quote(text, quote):
    """Return (start, end) of the quote inside the pasted text, or None.

    Spaces and upper/lower case are ignored. Code finds the position, never
    the AI. If the quote is not in the text, nothing is returned.
    """
    if not isinstance(quote, str):
        return None
    quote = unicodedata.normalize("NFC", quote).strip()
    words = quote.split()
    if not words:
        return None
    pattern = r"\s+".join("".join(_char_pattern(c) for c in w) for w in words)
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return None
    return match.start(), match.end()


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
    return good, errors