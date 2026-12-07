TBC = "To be confirmed"


def _confirmed(items, category):
    return [
        i["point"]
        for i in items
        if i["label"] == "Confirmed" and i["category"] == category
    ]


def _lower_first(text):
    return text[:1].lower() + text[1:]


def _line(name, values):
    values = [_lower_first(v) for v in values]
    if values:
        return f"{name}: {', '.join(values)}."
    return f"{name}: {TBC}."


def build_brief_text(items):
    constraints = _confirmed(items, "constraint")
    style = [c for c in constraints if "style" in c.lower()]
    budget = [c for c in constraints if "budget" in c.lower()]
    other = [c for c in constraints if c not in style and c not in budget]

    lines = [
        _line("Project", _confirmed(items, "deliverable")),
        _line("Deliverables", _confirmed(items, "feature")),
        _line("Client provides", _confirmed(items, "responsibility")),
        _line("Style", style),
        _line("Deadline", _confirmed(items, "date")),
        _line("Budget", budget),
    ]
    if other:
        lines.append(_line("Constraints", other))
    return "\n".join(lines)


def build_checklist(items):
    return _confirmed(items, "feature") + _confirmed(items, "responsibility")


def build_questions(items):
    candidates = [
        i for i in items
        if i["label"] in ("Unclear", "Missing") and i.get("question")
    ]
    candidates.sort(key=lambda i: i.get("priority") or 3)

    seen = set()
    questions = []
    for i in candidates:
        if i["question"] in seen:
            continue
        seen.add(i["question"])
        questions.append({
            "priority": i.get("priority") or 3,
            "text": i["question"],
        })
    return questions


def build(items):
    return {
        "briefText": build_brief_text(items),
        "checklist": build_checklist(items),
        "questions": build_questions(items),
    }
