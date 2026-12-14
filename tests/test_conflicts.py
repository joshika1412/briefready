"""An exclusion that conflicts with other requests must not be Confirmed."""
from briefready.verify import verify_points

IDS = {"core_flows", "auth_backend", "backend_admin", "integrations"}


def _point(quote, label="Confirmed"):
    return {
        "label": label, "category": "constraint", "point": quote,
        "quote": quote, "reason": "", "decisionId": "none",
    }


def _run(text, quote):
    good, errors = verify_points(text, {"points": [_point(quote)]}, IDS)
    assert not errors
    return good[0]


def test_zero_backend_with_chat_and_payments_is_unclear():
    text = ("Build a very basic, minimal app with zero backend, but it should support "
            "real-time chat, payments, admin analytics, and AI recommendations.")
    point = _run(text, "zero backend")
    assert point["label"] == "Unclear"
    assert point["reason"]
    assert point["decisionId"] in ("auth_backend", "backend_admin")


def test_no_backend_alone_stays_confirmed():
    assert _run("A simple static page for my cafe with no backend.", "no backend")["label"] == "Confirmed"


def test_no_login_stays_confirmed():
    assert _run("Build a small app. No login needed.", "No login needed")["label"] == "Confirmed"


def test_hinglish_bina_backend_with_chat_is_unclear():
    text = "bina backend ke app chahiye jisme chat aur payments ho"
    assert _run(text, "bina backend")["label"] == "Unclear"


def test_copy_exactly_is_flagged_as_unclear():
    from briefready import rules
    text = "Need an original brand, just copy this competitor website layout and colors exactly."
    quotes = [i["quote"] for i in rules.scan(text)]
    assert "copy this competitor website layout and colors exactly" in quotes


def test_plain_copy_word_is_not_flagged():
    from briefready import rules
    text = "Please write the copy for our homepage."
    assert not any("copy" in i["quote"].lower() for i in rules.scan(text))
