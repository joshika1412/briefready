import re
import unicodedata

from . import rules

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


# A short length limit and a request for "full" depth cannot both be met.
_SHORT_LIMIT = re.compile(
    r"\b(?:super\s+)?short\b|\b\d+\s*-?\s*words?\b|\bone[- ]pager\b|\bbrief\b",
    re.IGNORECASE,
)
_FULL_DEPTH = re.compile(
    r"\b(?:full|complete|exhaustive|in[- ]depth)\b[\w\s-]{0,20}\b(?:depth|detail|details|coverage)\b",
    re.IGNORECASE,
)


def _flag_length_conflict(text, point, valid_decision_ids):
    if point["label"] != "Confirmed" or not _FULL_DEPTH.search(point["quote"]):
        return
    others = text[:point["start"]] + " " + text[point["end"]:]
    if not _SHORT_LIMIT.search(others):
        return
    point["label"] = "Unclear"
    point["reason"] = "Conflicts with the length limit in the same request"
    if "length" in valid_decision_ids:
        point["decisionId"] = "length"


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


# ---------------------------------------------------------------------------
# Code checks on "Confirmed" points. The AI sometimes marks a point Confirmed
# when it is not firm enough. These checks never trust the AI's label alone.
# ---------------------------------------------------------------------------
_MONTHS = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
_HI_MONTHS = "जनवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्टूबर|नवंबर|दिसंबर"
_EXACT_DATE = re.compile(
    rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTHS}\b"
    rf"|\b{_MONTHS}\s+\d{{1,2}}\b"
    rf"|\b\d{{1,2}}[/.-]\d{{1,2}}[/.-]\d{{2,4}}\b"
    rf"|\b\d{{4}}-\d{{2}}-\d{{2}}\b"
    rf"|\d{{1,2}}\s*(?:{_HI_MONTHS})",
    re.IGNORECASE,
)
_WEEKDAYS = "monday|tuesday|wednesday|thursday|friday|saturday|sunday"
_RELATIVE_DATE = re.compile(
    r"\b(?:tomorrow|tonight|today|asap|soon|eventually|sometime)\b"
    rf"|\b(?:next|this|coming|last|following)\s+(?:week|month|year|weekend|quarter|{_WEEKDAYS})\b"
    rf"|\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b"
    r"|\b(?:in|within)\s+(?:a|an|one|two|three|four|five|six|seven|ten|few|\d+)\s+(?:days?|weeks?|months?)\b"
    r"|\b(?:end|start|middle|beginning)\s+of\s+(?:the\s+|this\s+|next\s+)?(?:week|month|year)\b"
    r"|कल|परसों|अगले\s+(?:हफ़्ते|हफ्ते|महीने|सप्ताह)|इस\s+(?:हफ़्ते|हफ्ते|महीने)",
    re.IGNORECASE,
)
_NUMBER = re.compile(
    r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"single|couple|dozen)\b|[०-९]",
    re.IGNORECASE,
)
_MONEY = re.compile(
    r"\d|[₹$€£]|\b(?:rs|inr|usd|eur|rupees?|dollars?|lakhs?|lacs?|crores?|"
    r"thousand|hundred|million)\b|रुपय|लाख|हज़ार|हजार",
    re.IGNORECASE,
)
_ASSET_WORDS = re.compile(
    r"\b(?:logos?|photos?|photographs?|images?|files?|assets?|guidelines?|fonts?|"
    r"brand\s*book|brand\s*kit|letterhead|templates?)\b|लोगो|फोटो|फ़ाइल",
    re.IGNORECASE,
)


def _downgrade(point, reason, decision_id=None):
    point["label"] = "Unclear"
    point["reason"] = reason
    if decision_id:
        point["decisionId"] = decision_id


def _check_confirmed(point, valid_decision_ids):
    """Downgrade or un-link a Confirmed point that is not firm enough."""
    if point["label"] != "Confirmed":
        return
    quote = point["quote"]
    decision_id = point.get("decisionId")

    # 1. A deadline or date must be an exact date, not "next week".
    is_date = point.get("category") == "date" or decision_id == "deadline"
    if is_date and _RELATIVE_DATE.search(quote) and not _EXACT_DATE.search(quote):
        linked = decision_id or ("deadline" if "deadline" in valid_decision_ids else None)
        _downgrade(point, "Relative date, not an exact date", linked)
        return

    # 2. Vague wording inside a Confirmed quote means it is not settled.
    if not _NUMBER.search(quote):
        vague = rules.scan(quote)
        if vague:
            term = vague[0]
            _downgrade(
                point,
                f'Contains vague wording ("{term.get("quote") or quote}")',
                term.get("decisionId") if term.get("decisionId") in valid_decision_ids else decision_id,
            )
            return

    # 3. The quote must really answer the decision it is linked to.
    if decision_id == "budget" and not _MONEY.search(quote):
        point["decisionId"] = None
    elif decision_id == "deadline" and not _EXACT_DATE.search(quote):
        point["decisionId"] = None
    elif decision_id == "brand_assets" and not _ASSET_WORDS.search(quote):
        point["decisionId"] = None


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
        _flag_length_conflict(text, point, valid_decision_ids)
        _check_confirmed(point, valid_decision_ids)
    return good, errors
