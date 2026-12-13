TBC = "To be confirmed"
USER = "user-provided"
CHOSEN = "chosen by the client"

# Labels whose points may appear in the brief.
BRIEF_LABELS = ("Confirmed", USER, CHOSEN)


def _lower_first(text):
    return text[:1].lower() + text[1:]


def _display(item):
    # Returns (text, keep_case). Client-quoted points are lower-cased at the
    # start of a sentence; user-provided and chosen points keep their wording.
    point = item["point"]
    if item["label"] == USER:
        return f"{point} ({USER})", True
    if item["label"] == CHOSEN:
        return f"{point} ({CHOSEN})", True
    return point, False


def _entries(items, test):
    return [
        _display(i)
        for i in items
        if i["label"] in BRIEF_LABELS and test(i)
    ]


def _is_style(item):
    if item["category"] == "style":
        return True
    return item["category"] == "constraint" and "style" in item["point"].lower()


def _is_budget(item):
    if item.get("decisionId") == "budget":
        return True
    return item["category"] == "constraint" and "budget" in item["point"].lower()


def _line(name, entries):
    values = [text if keep else _lower_first(text) for text, keep in entries]
    if values:
        return f"{name}: {', '.join(values)}."
    return f"{name}: {TBC}."


def build_brief_text(items):
    style = _entries(items, _is_style)
    budget = _entries(
        items, lambda i: not _is_style(i) and _is_budget(i) and i["category"] != "date"
    )
    other = _entries(
        items,
        lambda i: i["category"] == "constraint"
        and not _is_style(i)
        and not _is_budget(i),
    )

    lines = [
        _line("Project", _entries(items, lambda i: i["category"] == "deliverable")),
        _line("Deliverables", _entries(items, lambda i: i["category"] == "feature")),
        _line("Client provides", _entries(items, lambda i: i["category"] == "responsibility")),
        _line("Style", style),
        _line("Deadline", _entries(items, lambda i: i["category"] == "date")),
        _line("Budget", budget),
    ]
    if other:
        lines.append(_line("Constraints", other))
    return "\n".join(lines)


def build_checklist(items):
    features = _entries(items, lambda i: i["category"] == "feature")
    duties = _entries(items, lambda i: i["category"] == "responsibility")
    return [text for text, _ in features + duties]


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
