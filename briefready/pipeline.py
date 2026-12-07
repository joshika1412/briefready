import re

from . import brief, extract, missing, rules

MAX_CHARS = 5000

# Words that hint at the project type. Code decides this, not the AI.
KEYWORDS = {
    "website": [
        r"website", r"web site", r"landing page", r"web ?page",
        r"online store", r"e-?commerce", r"\bsite\b", r"wordpress", r"shopify",
    ],
    "app": [
        r"\bapps?\b", r"mobile application", r"android", r"\bios\b",
        r"application", r"software", r"dashboard",
    ],
    "design": [
        r"\blogo\b", r"poster", r"banner", r"brand", r"flyer", r"brochure",
        r"\bui\b", r"\bux\b", r"wireframe", r"mockup", r"graphic", r"design",
    ],
    "content": [
        r"\bblog", r"article", r"copywriting", r"\bcontent\b", r"caption",
        r"newsletter", r"script", r"\bposts?\b", r"video",
    ],
}


def detect_project_type(text):
    lower = text.lower()
    best, best_score = "other", 0
    for project_type, patterns in KEYWORDS.items():
        score = sum(1 for p in patterns if re.search(p, lower))
        if score > best_score:
            best, best_score = project_type, score
    return best


def _overlaps(item, others):
    return any(
        item["start"] < o["end"] and item["end"] > o["start"] for o in others
    )


def review(text):
    # Empty text is an error. app.py catches it and shows a message.
    if not text or not text.strip():
        raise ValueError("Empty request")

    # Cut long text and remember that we did.
    truncated = len(text) > MAX_CHARS
    text = text[:MAX_CHARS]

    project_type = detect_project_type(text)

    # Step 1: rules (always run, no AI needed).
    unclear = rules.scan(text)

    # Step 2: AI extraction. Every quote is checked in code inside extract.
    mode = "ai"
    ai_error = None
    ai_points = []
    try:
        ai_points = extract.extract_points(text, project_type)
    except Exception as error:  # no key, timeout, network: fall back to rules-only
        mode = "rules-only"
        ai_error = f"{type(error).__name__}: {str(error)[:150]}"

    # Step 3: merge. AI Confirmed always. AI Unclear only if the rules missed it.
    confirmed = [p for p in ai_points if p["label"] == "Confirmed"]
    extra_unclear = [
        p for p in ai_points
        if p["label"] == "Unclear" and not _overlaps(p, unclear)
    ]
    found = sorted(confirmed + unclear + extra_unclear, key=lambda i: i["start"])
    c = u = 0
    for item in found:
        if item["label"] == "Confirmed":
            c += 1
            item["id"] = f"c{c}"
        else:
            u += 1
            item["id"] = f"u{u}"

    # Step 4: any decision the AI touched (Confirmed or Unclear) is not Missing.
    covered = {p["decisionId"] for p in ai_points if p.get("decisionId")}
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