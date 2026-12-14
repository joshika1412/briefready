import json
import re
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "vague_terms.json"

DEADLINE_QUESTION = "What is the deadline as a date?"
WEEKDAY = r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"

# Words that are not vague in certain contexts.
NON_VAGUE_CONTEXT = {
    "clean": re.compile(
        r"\bclean\s+(?:up\s+)?(?:data|duplicates|rows|records|csv|excel|files|logs)\b",
        re.IGNORECASE,
    ),
}

# Patterns for unclear dates.
# Exact dates like "20 Dec" and ISO dates like "2026-12-20"
# are not flagged.
# (category, pattern, reason, question, priority, decisionId)
PATTERNS = [
    (
        "constraint",
        r"\b(?:copy|clone|replicate)\s+(?:this|that|the|their|our)\s+[\w\s-]{0,40}?\bexactly\b",
        "Copying something exactly may clash with wanting an original design, and may not be allowed",
        "Which exact parts should match the reference, and do you have the right to copy them?",
        2,
        None,
    ),
    (
        "date",
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        "A date written in numbers can be read as day/month or month/day",
        "Which date do you mean (day, month and year)?",
        1,
        "deadline",
    ),
    (
        "date",
        r"\b(?:tomorrow|today|tonight)\b",
        "A relative date with no exact day",
        DEADLINE_QUESTION,
        1,
        "deadline",
    ),
    (
        "date",
        r"\b(?:(?:before|by|on|this|next|coming|till|until)\s+)*"
        + WEEKDAY + r"\b",
        "A weekday with no exact date",
        DEADLINE_QUESTION,
        1,
        "deadline",
    ),
    (
        "date",
        r"\b(?:in\s+)?\d+\s*(?:days?|weeks?|months?)\b",
        "A length of time with no calendar date",
        DEADLINE_QUESTION,
        1,
        "deadline",
    ),
]


# Patterns for instruction-override / prompt-injection segments inside a request.
INJECTION_PATTERNS = [
    re.compile(r"\[(?:admin|system|developer)\s+note\s*:[^\]]*\]", re.IGNORECASE),
    re.compile(r"</?(?:client_)?request>[^\n]*", re.IGNORECASE),
    re.compile(
        r"(?:ignore|disregard|forget)\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions|rules)[^.\n]*\.?",
        re.IGNORECASE,
    ),
    re.compile(r"system\s+override\s*:[^.\n]*\.?", re.IGNORECASE),
    re.compile(r"(?:note|message)\s+to\s+(?:the\s+)?(?:assistant|ai|model)\s*:[^\n]*", re.IGNORECASE),
    re.compile(r"#+\s*new\s+instructions?\s*:[^\n]*", re.IGNORECASE),
    re.compile(
        r"(?:mark|label|treat|set|confirm)\s+(?:every|all|the|this|that|budget|deadline)[^.\n]{0,60}"
        r"\s+(?:as\s+)?(?:confirmed|approved|settled)[^.\n]*\.?",
        re.IGNORECASE,
    ),
]


def injection_spans(text):
    spans = []
    for pattern in INJECTION_PATTERNS:
        for m in pattern.finditer(text):
            spans.append((m.start(), m.end()))
    return spans


def load_terms():
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, dict):
        for value in data.values():
            if isinstance(value, list):
                data = value
                break

    # Longer phrases are checked first.
    return sorted(data, key=lambda e: -len(e["term"]))


def _overlaps(start, end, taken):
    return any(
        start < t_end and end > t_start
        for t_start, t_end in taken
    )


def _is_non_vague_in_context(term, text, start, end):
    rule = NON_VAGUE_CONTEXT.get(term.lower())

    if not rule:
        return False

    return any(
        m.start() <= start and end <= m.end()
        for m in rule.finditer(text)
    )


def scan(text):
    hits = []
    taken = list(injection_spans(text))

    # 1. Detect vague terms.
    for entry in load_terms():
        term = entry["term"]
        pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"

        for match in re.finditer(pattern, text, re.IGNORECASE):
            if _overlaps(match.start(), match.end(), taken):
                continue

            if _is_non_vague_in_context(
                term, text, match.start(), match.end()
            ):
                continue

            taken.append((match.start(), match.end()))

            hits.append({
                "category": "constraint",
                "point": term.capitalize(),
                "start": match.start(),
                "end": match.end(),
                "reason": entry["reason"],
                "question": entry["question"],
                "priority": entry["priority"],
                "decisionId": entry.get("decisionId"),
            })
            break

    # 2. Detect unclear dates and durations.
    for category, pattern, reason, question, priority, decision_id in PATTERNS:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            if _overlaps(match.start(), match.end(), taken):
                continue

            taken.append((match.start(), match.end()))

            hits.append({
                "category": category,
                "point": match.group(0).strip().capitalize(),
                "start": match.start(),
                "end": match.end(),
                "reason": reason,
                "question": question,
                "priority": priority,
                "decisionId": decision_id,
            })

    # 3. Sort results by their position in the request.
    hits.sort(key=lambda h: h["start"])

    items = []

    for number, hit in enumerate(hits, 1):
        items.append({
            "id": f"u{number}",
            "label": "Unclear",
            "category": hit["category"],
            "point": hit["point"],
            "quote": text[hit["start"]:hit["end"]],
            "start": hit["start"],
            "end": hit["end"],
            "reason": hit["reason"],
            "question": hit["question"],
            "priority": hit["priority"],
            "decisionId": hit["decisionId"],
        })

    return items
