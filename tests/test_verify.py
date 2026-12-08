
from briefready.verify import find_quote, verify_points


def test_valid_quote_is_accepted():
    text = "Please deliver the report by Friday."

    data = {
        "points": [
            {
                "label": "Confirmed",
                "category": "deliverable",
                "point": "Deliver the report",
                "quote": "deliver the report",
                "decisionId": "D1",
            }
        ]
    }

    good, errors = verify_points(text, data, {"D1"})

    assert len(good) == 1
    assert errors == []
    assert good[0]["quote"] == "deliver the report"


def test_fake_quote_is_rejected():
    text = "Please deliver the report by Friday."

    data = {
        "points": [
            {
                "label": "Confirmed",
                "category": "deliverable",
                "point": "Submit the presentation",
                "quote": "submit the presentation",
            }
        ]
    }

    good, errors = verify_points(text, data, set())

    assert good == []
    assert len(errors) == 1
    assert "not in the request" in errors[0]


def test_invalid_label_is_rejected():
    text = "Please deliver the report by Friday."

    data = {
        "points": [
            {
                "label": "Missing",
                "category": "deliverable",
                "point": "Deliver the report",
                "quote": "deliver the report",
            }
        ]
    }

    good, errors = verify_points(text, data, set())

    assert good == []
    assert len(errors) == 1
    assert "Bad label" in errors[0]


def test_case_and_extra_spaces_are_ignored():
    text = "Please deliver the report by Friday."

    quote = "DELIVER    THE report BY Friday"

    assert find_quote(text, quote) is not None

def test_partial_word_quote_is_rejected():
    text = "The report is already reported."

    assert find_quote(text, "report") is not None
    assert find_quote("The item was reported.", "report") is None

def test_invalid_category_is_rejected():
    text = "Please deliver the report."

    data = {
        "points": [
            {
                "label": "Confirmed",
                "category": "payment_method",
                "point": "Deliver the report",
                "quote": "deliver the report",
            }
        ]
    }

    good, errors = verify_points(text, data, set())

    assert good == []
    assert len(errors) == 1
    assert "Bad category" in errors[0]

def test_missing_points_list_is_rejected():
    data = {"result": "some unexpected response"}

    good, errors = verify_points(
        "Please deliver the report.",
        data,
        set()
    )

    assert good == []
    assert len(errors) == 1
    assert "list called points" in errors[0]
def test_invalid_decision_id_is_removed():
    text = "Please deliver the report."

    data = {
        "points": [
            {
                "label": "Confirmed",
                "category": "deliverable",
                "point": "Deliver the report",
                "quote": "deliver the report",
                "decisionId": "not-real",
            }
        ]
    }

    good, errors = verify_points(text, data, {"valid-id"})

    assert len(good) == 1
    assert good[0]["decisionId"] is None
    assert errors == []