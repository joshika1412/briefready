"""Apply user edits to a review result. No AI call is ever made here.

apply_edits(result, edits, text) returns a new result with a rebuilt brief,
checklist, questions and Missing list. The evidence-or-silence rule holds:
an edited point is either re-verified against the original request text, or
it is labelled "user-provided". A style picked from a card is labelled
"chosen by the client". Nothing unverified is ever left unlabelled.
"""
import copy
import json
from pathlib import Path

from . import brief, missing, verify

STYLES_FILE = Path(__file__).resolve().parent.parent / "data" / "styles.json"

USER = "user-provided"
CHOSEN = "chosen by the client"
BRIEF_LABELS = ("Confirmed", USER, CHOSEN)
CATEGORIES = ("deliverable", "feature", "constraint", "date", "responsibility", "style")
MAX_POINT = 300
MAX_EDITS = 50


def _clean(value):
    # Plain text only: no control characters, single spaces, capped length.
    if not isinstance(value, str):
        return ""
    value = "".join(ch if ch >= " " else " " for ch in value)
    return " ".join(value.split())[:MAX_POINT]


def load_styles():
    with open(STYLES_FILE, encoding="utf-8") as f:
        data = json.load(f)
    styles = data.get("styles", []) if isinstance(data, dict) else data
    return {s["id"]: s for s in styles}


def _flatten(edits, errors, depth=0):
    if isinstance(edits, dict):
        edits = [edits]
    if not isinstance(edits, list) or depth > 3:
        errors.append("The edits were not in a valid format.")
        return []
    flat = []
    for edit in edits:
        if not isinstance(edit, dict):
            errors.append("One edit was not in a valid format.")
            continue
        kind = edit.get("type")
        if kind == "multi_edit":
            flat += _flatten(edit.get("edits") or [], errors, depth + 1)
        elif kind == "repeat_edit":
            inner = {k: v for k, v in edit.items() if k not in ("type", "times")}
            inner["type"] = "edit"
            times = edit.get("times") if isinstance(edit.get("times"), int) else 1
            flat += [dict(inner) for _ in range(max(1, min(times, 5)))]
        else:
            flat.append(edit)
    return flat[:MAX_EDITS]


def _find(items, target_id):
    for item in items:
        if item.get("id") == target_id:
            return item
    return None


def _new_id(items):
    numbers = [
        int(i["id"][1:]) for i in items
        if isinstance(i.get("id"), str) and i["id"][:1] == "c" and i["id"][1:].isdigit()
    ]
    return f"c{max(numbers, default=0) + 1}"


def _valid_decision(project_type, decision_id):
    if not isinstance(decision_id, str):
        return None
    ids = {d["id"] for d in missing.decisions_for(project_type)}
    return decision_id if decision_id in ids else None


def _verify_or_label(item, text, point, quote):
    found = verify.find_quote(text, quote) if quote else None
    if found:
        start, end = found
        item.update(
            point=point, quote=text[start:end], start=start, end=end,
            label="Confirmed", verificationStatus="verified",
        )
    else:
        item.update(
            point=point, quote=None, start=None, end=None,
            label=USER, verificationStatus=USER,
        )
    item["edited"] = True


def _edit(items, edit, text, errors):
    item = _find(items, edit.get("targetId"))
    if item is None or item.get("label") not in BRIEF_LABELS:
        errors.append("That point can not be edited.")
        return
    point = _clean(edit.get("newPoint"))
    if not point:
        errors.append("Edit rejected: a point can not be empty. Delete it instead.")
        return
    quote = _clean(edit.get("newQuote")) or point
    _verify_or_label(item, text, point, quote)


def _delete(items, edit, errors):
    item = _find(items, edit.get("targetId"))
    if item is None or item.get("label") == "Missing":
        errors.append("That point can not be deleted.")
        return
    items.remove(item)


def _add(items, edit, text, project_type, errors):
    point = _clean(edit.get("point"))
    if not point:
        errors.append("Add rejected: a point can not be empty.")
        return
    category = edit.get("category") if edit.get("category") in CATEGORIES else "constraint"
    item = {
        "id": _new_id(items),
        "category": category,
        "decisionId": _valid_decision(project_type, edit.get("decisionId")),
        "reason": None, "question": None, "priority": None,
    }
    _verify_or_label(item, text, point, _clean(edit.get("quote")))
    items.append(item)


def _promote(items, edit, project_type, errors):
    item = _find(items, edit.get("targetId"))
    point = _clean(edit.get("newPoint"))
    if item is None or item.get("label") != "Unclear" or not point:
        errors.append("That point can not be confirmed.")
        return
    category = edit.get("category") if edit.get("category") in CATEGORIES else item.get("category", "constraint")
    item.update(
        id=_new_id(items), point=point, category=category,
        decisionId=_valid_decision(project_type, edit.get("decisionId")) or item.get("decisionId"),
        label=USER, verificationStatus=USER, edited=True,
        quote=None, start=None, end=None,
        reason=None, question=None, priority=None,
    )


def _select_style(items, edit, project_type, errors):
    style = load_styles().get(edit.get("styleId"))
    if style is None:
        errors.append("That style does not exist.")
        return
    item = _find(items, edit.get("targetId"))
    if item is None:
        item = {
            "id": _new_id(items), "quote": None, "start": None, "end": None,
            "decisionId": _valid_decision(project_type, "style_refs")
            or _valid_decision(project_type, "references"),
        }
        items.append(item)
    elif item.get("label") not in ("Unclear", CHOSEN):
        errors.append("A style can only be chosen for an unclear style point.")
        return
    # Only one chosen style at a time.
    for other in [i for i in items if i is not item and i.get("label") == CHOSEN]:
        items.remove(other)
    item.update(
        point=style["name"], styleId=style["id"], category="style",
        label=CHOSEN, verificationStatus=CHOSEN, edited=True,
        reason=None, question=None, priority=None,
    )


def _skip_style(items, edit):
    item = _find(items, edit.get("targetId"))
    if item is not None:
        item["styleSkipped"] = True


def _apply_one(items, edit, text, project_type, errors):
    kind = edit.get("type")
    if kind == "edit":
        _edit(items, edit, text, errors)
    elif kind == "delete":
        _delete(items, edit, errors)
    elif kind == "delete_all_confirmed":
        items[:] = [i for i in items if i.get("label") not in BRIEF_LABELS]
    elif kind == "add":
        _add(items, edit, text, project_type, errors)
    elif kind == "promote_unclear":
        _promote(items, edit, project_type, errors)
    elif kind == "select_style":
        _select_style(items, edit, project_type, errors)
    elif kind == "skip_style":
        _skip_style(items, edit)
    else:
        errors.append(f"Unknown edit type: {str(kind)[:30]}")


def apply_edits(result, edits, text=""):
    """Return a new result with the edits applied. The input is not changed."""
    out = copy.deepcopy(result)
    project_type = out.get("projectType")
    items = [i for i in (out.get("items") or []) if i.get("label") != "Missing"]
    text = text if isinstance(text, str) else ""
    errors = []

    for edit in _flatten(edits, errors):
        try:
            _apply_one(items, edit, text, project_type, errors)
        except Exception as error:  # never crash the page
            errors.append(f"An edit failed: {type(error).__name__}")

    covered = {i["decisionId"] for i in items if i.get("decisionId")}
    all_items = items + missing.find_missing(project_type, covered)
    built = brief.build(all_items)

    out["items"] = all_items
    out["briefText"] = built["briefText"]
    out["checklist"] = built["checklist"]
    out["questions"] = built["questions"]
    out["edited"] = True
    out["editErrors"] = errors
    return out
