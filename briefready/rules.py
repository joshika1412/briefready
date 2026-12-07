cat > briefready/rules.py << 'EOF'
import json
import re
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "vague_terms.json"

MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|"
    r"dec(?:ember)?)"
)

# (category, pattern, reason, question, priority)
PATTERNS = [
    (
        "date",
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        "A date written in numbers can be read in more than one way",
        "Can you confirm this date, including the year?",
        1,
    ),
    (
        "date",
        r"\b\d{1,2}(?:st|nd|rd|th)?\s+" + MONTH + r"\b(?:\s+\d{4})?",
        "The date has no year or time, so it may be read in more than one way",
        "Can you confirm this date, including the year?",
        1,
    ),
    (
        "date",
        r"\b" + MONTH + r"\s+\d{1,2}(?:st|nd|rd|th)?\b(?:,?\s+\d{4})?",
        "The date has no year or time, so it may be read in more than one way",
        "Can you confirm this date, including the year?",
        1,
    ),
    (
        "constraint",
        r"(?:[\u20b9$\u20ac\u00a3]|(?<![a-z])(?:rs\.?|inr|usd))\s?\d[\d,]*(?:\.\d+)?\s?(?:k|lakh|lakhs|crore|m)?\b",
        "An amount alone does not say if it is the total budget or what it covers",
        "Is this the total budget, and what must it cover?",
        2,
    ),
    (
        "constraint",
        r"\b\d[\d,]*(?:\.\d+)?\s?(?:rupees|dollars|usd|inr|k)\b",
        "An amount alone does not say if it is the total budget or what it covers",
        "Is this the total budget, and what must it cover?",
        2,
    ),
    (
        "constraint",
        r"\b\d+\b",
        "A number alone can be read in more than one way",
        "What exactly does this number refer to?",
        3,
    ),
]


def load_terms():
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        for value in data.values():
            if isinstance(value, list):
                data = value
                break
    return data


def _overlaps(start, end, taken):
    return any(start < t_end and end > t_start for t_start, t_end in taken)


def scan(text):
    hits = []
    taken = []

    # 1. Vague terms from Prajna's list (first match of each term).
    for entry in load_terms():
        term = entry["term"]
        pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"
        match = re.search(pattern, text, re.IGNORECASE)
        if match and not _overlaps(match.start(), match.end(), taken):
            taken.append((match.start(), match.end()))
            hits.append({
                "category": "constraint",
                "point": term.capitalize(),
                "start": match.start(),
                "end": match.end(),
                "reason": entry["reason"],
                "question": entry["question"],
                "priority": entry["priority"],
            })

    # 2. Dates, money amounts and numbers (every match).
    for category, pattern, reason, question, priority in PATTERNS:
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
            })

    # 3. Sort by position and build the final items.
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
        })
    return items
EOF
