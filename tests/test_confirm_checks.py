from briefready.verify import verify_points

IDS = {"budget", "deadline", "pages", "brand_assets", "style_refs"}


def _confirmed(text, quote, decision_id=None, category="feature"):
    data = {"points": [{
        "label": "Confirmed", "category": category, "point": quote,
        "quote": quote, "decisionId": decision_id,
    }]}
    good, errors = verify_points(text, data, IDS)
    assert errors == []
    return good[0]


def test_relative_deadline_is_downgraded():
    p = _confirmed("Need it by next Friday.", "by next Friday", "deadline", "date")
    assert p["label"] == "Unclear"
    assert p["decisionId"] == "deadline"


def test_exact_date_stays_confirmed():
    p = _confirmed("Live by 20 Dec 2026.", "by 20 Dec 2026", "deadline", "date")
    assert p["label"] == "Confirmed"
    assert p["decisionId"] == "deadline"


def test_vague_word_inside_confirmed_quote_is_downgraded():
    p = _confirmed("We want a modern look.", "modern look", "style_refs")
    assert p["label"] == "Unclear"


def test_vague_word_with_a_number_is_kept():
    p = _confirmed("A simple 5-page site.", "simple 5-page site", "pages")
    assert p["label"] == "Confirmed"


def test_budget_without_a_number_does_not_settle_budget():
    p = _confirmed("The budget is fixed.", "budget is fixed", "budget", "constraint")
    assert p["decisionId"] is None


def test_budget_with_amount_settles_budget():
    p = _confirmed("Budget is Rs 25,000.", "Rs 25,000", "budget", "constraint")
    assert p["label"] == "Confirmed"
    assert p["decisionId"] == "budget"


def test_colours_alone_are_not_brand_assets():
    p = _confirmed("Use blue and white.", "blue and white", "brand_assets")
    assert p["decisionId"] is None


def test_existing_logo_settles_brand_assets():
    p = _confirmed("We already have a logo file.", "already have a logo file", "brand_assets")
    assert p["decisionId"] == "brand_assets"
