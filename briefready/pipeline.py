import re

from . import brief, missing, rules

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


def review(text):
    # Empty text is an error. app.py catches it and shows a message.
    if not text or not text.strip():
        raise ValueError("Empty request")

    # Cut long text and remember that we did.
    truncated = len(text) > MAX_CHARS
    text = text[:MAX_CHARS]

    project_type = detect_project_type(text)

    # Rules only for now. The AI step will add Confirmed items later.
    unclear = rules.scan(text)
    open_decisions = missing.find_missing(project_type, [])
    items = unclear + open_decisions

    built = brief.build(items)
    return {
        "mode": "rules-only",
        "truncated": truncated,
        "projectType": project_type,
        "items": items,
        "briefText": built["briefText"],
        "checklist": built["checklist"],
        "questions": built["questions"],
    }
