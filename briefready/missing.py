import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "checklists.json"


def load_checklists():
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def decisions_for(project_type):
    # Returns the decisions for a project type. Unknown types use "other".
    lists = load_checklists()
    by_type = {entry["projectType"]: entry["decisions"] for entry in lists}
    return by_type.get(project_type) or by_type.get("other") or []


def find_missing(project_type, settled_ids):
    # settled_ids: decision ids the client already settled (verified quotes).
    settled = set(settled_ids or [])
    open_decisions = [
        d for d in decisions_for(project_type) if d["id"] not in settled
    ]
    # Most important first: low priority number, then high weight.
    open_decisions.sort(key=lambda d: (d["priority"], -d["weight"]))

    items = []
    for number, d in enumerate(open_decisions, 1):
        items.append({
            "id": f"m{number}",
            "label": "Missing",
            "category": "decision",
            "point": d["name"],
            "quote": None,
            "start": None,
            "end": None,
            "reason": "Not mentioned",
            "question": d["question"],
            "priority": d["priority"],
            "decisionId": d["id"],
            "weight": d["weight"],
        })
    return items
