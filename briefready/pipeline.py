import re
import unicodedata

from . import brief, extract, missing, rules

MAX_CHARS = 5000
VALID_TYPES = {"website", "app", "design", "content", "other"}

KEYWORDS = {
    "website": [
        r"website", r"web site", r"landing page(?!\s+copy)", r"web ?page",
        r"online store", r"e-?commerce", r"\bsite\b", r"wordpress", r"shopify",
        r"वेबसाइट", r"वेब\s?साइट", r"साइट", r"ऑनलाइन\s?स्टोर", r"ई-?कॉमर्स",
    ],
    "app": [
        r"\bapps?\b", r"mobile application", r"android", r"\bios\b",
        r"application", r"software", r"dashboard",
        r"ऐप", r"एप",
    ],
    "design": [
        r"\blogo\b", r"\bbrand\s+identity\b", r"poster", r"banner", r"brand", r"flyer", r"brochure",
        r"\bui\b", r"\bux\b", r"wireframe", r"mockup", r"graphic", r"design",
        r"पोस्टर", r"बैनर", r"लोगो", r"डिज़ाइन",
    ],
    "content": [
        r"\bblog", r"\bwrite\b", r"article", r"copywriting", r"\bcontent\b", r"caption",
        r"newsletter", r"script", r"\bposts?\b", r"video",
        r"ब्लॉग",
        r"\b(?:landing page|website|web|product|ad|sales)\s+copy\b",
        r"\bproduct descriptions?\b", r"\b\d+[-\s]?words?\b",
    ],
    "other": [
        r"\bpython\b", r"\bexcel\b", r"\bcsv\b", r"spreadsheet", r"airtable",
        r"\bnotion\b", r"\bmigrat(?:e|ing|ion)\b", r"\bautomat(?:e|ion|ing)\b",
        r"\bworkflow\b", r"\bdata\s+(?:cleaning|clean|entry|analysis)\b",
    ],
}


def detect_project_type(text):
    # NFC so Hindi letters with a dot (nukta) match however they were typed.
    lower = unicodedata.normalize("NFC", text).lower()
    best, best_score = "other", 0
    for project_type, patterns in KEYWORDS.items():
        score = sum(
            1 for p in patterns
            if re.search(unicodedata.normalize("NFC", p), lower)
        )
        if score > best_score:
            best, best_score = project_type, score
    return best


def _resolve_project_type(project_type, text):
    if isinstance(project_type, str):
        cleaned = project_type.strip().lower()
        if cleaned in VALID_TYPES:
            return cleaned
    return detect_project_type(text)


def _overlaps(item, others):
    return any(
        item["start"] < o["end"] and item["end"] > o["start"]
        for o in others
    )


def _add_question(point, decisions):
    if point.get("question"):
        return
    by_id = {d["id"]: d for d in decisions}
    decision = by_id.get(point.get("decisionId"))
    if decision:
        point["question"] = decision["question"]
        point["priority"] = decision["priority"]
    else:
        quote = point.get("quote") or "this requirement"
        point["question"] = f'Can you clarify "{quote}"?'
        point["priority"] = 3


def review(text, project_type=None, use_ai=True):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty request")

    truncated = len(text) > MAX_CHARS
    text = text[:MAX_CHARS]
    project_type = _resolve_project_type(project_type, text)

    unclear = rules.scan(text)

    mode = "ai"
    ai_error = None
    ai_points = []
    try:
        if not use_ai:
            raise RuntimeError("AI step skipped on purpose")
        ai_points = extract.extract_points(text, project_type)
    except Exception as error:
        mode = "rules-only"
        if use_ai:
            ai_error = f"{type(error).__name__}: {str(error)[:150]}"
            print(f"[AI FALLBACK] {ai_error}")

    # Drop anything the AI reported from inside instruction-override text.
    ignored_spans = rules.injection_spans(text)
    if ignored_spans:
        ai_points = [
            p for p in ai_points
            if not any(p["start"] < e and p["end"] > s for s, e in ignored_spans)
        ]

    confirmed = [p for p in ai_points if p["label"] == "Confirmed"]
    extra_unclear = [
        p for p in ai_points
        if p["label"] == "Unclear" and not _overlaps(p, unclear)
    ]

    decisions = missing.decisions_for(project_type)
    for p in extra_unclear:
        _add_question(p, decisions)

    found = sorted(confirmed + unclear + extra_unclear, key=lambda i: i["start"])
    c = u = 0
    for item in found:
        if item["label"] == "Confirmed":
            c += 1
            item["id"] = f"c{c}"
        else:
            u += 1
            item["id"] = f"u{u}"

    # A decision is not Missing if the AI or the rules already touched it.
    covered = {p["decisionId"] for p in ai_points if p.get("decisionId")}
    covered |= {u["decisionId"] for u in unclear if u.get("decisionId")}
    open_decisions = missing.find_missing(project_type, covered)

    items = found + open_decisions
    built = brief.build(items)

    result = {
        "mode": mode,
        "truncated": truncated,
        "projectType": project_type,
        "items": items,
        "briefText": built["briefText"],
        "checklist": built["checklist"],
        "questions": built["questions"],
    }
    if ai_error:
        result["aiError"] = ai_error
    return result
