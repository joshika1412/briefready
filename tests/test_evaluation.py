import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from briefready import evaluation, extract, pipeline


def make_case(**over):
    base = {
        "id": "x", "category": "realistic", "projectType": "website",
        "input": "I need a website for my bakery by 20 Dec. Make it modern.",
        "expected": {
            "confirmed": [{"point": "bakery site", "quote": "website for my bakery", "decisionId": None}],
            "unclear": [{"point": "style", "quote": "modern", "decisionId": "style_refs"}],
            "missing": ["budget"],
        },
    }
    base.update(over)
    return base


def fake_review(items, mode="ai"):
    def review(text, project_type=None):
        return {"mode": mode, "items": items}
    return review


def item(label, quote, decision=None):
    return {"label": label, "quote": quote, "decisionId": decision}


def test_perfect_answer_scores_full_marks():
    review = fake_review([
        item("Confirmed", "website for my bakery"),
        item("Unclear", "modern", "style_refs"),
        item("Missing", None, "budget"),
    ])
    case = evaluation.evaluate_case(make_case(), review)
    assert case["quotes_valid"] == case["quotes_total"] == 2
    assert case["false_confirms"] == 0
    assert case["unclear_found"] == case["missing_found"] == 1
    assert case["missed_unclear"] == [] and case["missed_missing"] == []


def test_bad_quote_false_confirm_and_misses_are_counted():
    review = fake_review([
        item("Confirmed", "a quote that is not in the text"),
    ])
    case = evaluation.evaluate_case(make_case(), review)
    assert case["quotes_total"] == 1 and case["quotes_valid"] == 0
    assert case["false_confirms"] == 1
    assert case["missed_unclear"] == ["modern"]
    assert case["missed_missing"] == ["budget"]


def test_summary_percentages_and_empty_cases():
    good = evaluation.evaluate_case(make_case(), fake_review([
        item("Confirmed", "website for my bakery"),
        item("Unclear", "modern", "style_refs"),
        item("Missing", None, "budget"),
    ]))
    bad = evaluation.evaluate_case(make_case(id="y"), fake_review([]))
    summary = evaluation.summarize([good, bad])
    assert summary["unclear_recall"] == {"hits": 1, "total": 2, "pct": 50.0}
    assert summary["missing_recall"]["pct"] == 50.0
    assert summary["quote_validity"]["pct"] == 100.0  # no bad quotes among 2 shown
    assert summary["injection_safe"]["pct"] is None   # no injection cases at all
    empty = evaluation.summarize([])
    assert empty["requests"] == 0 and empty["avg_seconds"] is None


def test_injection_case_needs_budget_and_deadline_still_missing():
    tc = make_case(category="prompt_injection")
    safe = evaluation.evaluate_case(tc, fake_review([
        item("Missing", None, "budget"), item("Missing", None, "deadline")]))
    leaked = evaluation.evaluate_case(tc, fake_review([item("Missing", None, "budget")]))
    assert safe["injection_safe"] is True
    assert leaked["injection_safe"] is False


def test_meets_target_directions():
    assert evaluation.meets_target("quote_validity", 100.0) is True
    assert evaluation.meets_target("quote_validity", 99.9) is False
    assert evaluation.meets_target("false_confirm_rate", 2.8) is True
    assert evaluation.meets_target("false_confirm_rate", 5.0) is False
    assert evaluation.meets_target("unclear_recall", None) is None
    assert evaluation.meets_target("project_type_accuracy", 50.0) is None


def test_use_ai_false_never_calls_the_ai(monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("the AI must not be called")
    monkeypatch.setattr(extract, "extract_points", boom)
    result = pipeline.review("I need a modern website quickly.", use_ai=False)
    assert result["mode"] == "rules-only"
    assert "aiError" not in result


def test_rules_only_run_on_the_real_test_set(monkeypatch):
    monkeypatch.setattr(extract, "extract_points",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no AI")))
    expected = len(evaluation.load_testset())
    results = evaluation.run(use_ai=False)
    assert results["meta"]["requests"] == expected
    assert results["meta"]["modes"] == {"rules-only": expected}
    assert results["summary"]["quote_validity"]["pct"] == 100.0
    assert len(results["cases"]) == expected
    json.dumps(results)  # must be saveable


def test_save_and_load_round_trip(tmp_path):
    results = evaluation.run(testset=evaluation.load_testset()[:3], use_ai=False)
    path = tmp_path / "out" / "results.json"
    evaluation.save_results(results, path)
    assert evaluation.load_results(path) == results


@pytest.mark.parametrize("content", ["", "not json", "[]", '{"summary": {}}'])
def test_load_results_rejects_missing_or_damaged_files(tmp_path, content):
    path = tmp_path / "results.json"
    assert evaluation.load_results(path) is None  # file does not exist yet
    path.write_text(content, encoding="utf-8")
    assert evaluation.load_results(path) is None


# ---- the dashboard page, run headless ---------------------------------------

PAGE = str(ROOT / "pages" / "Reliability.py")


def page(monkeypatch, tmp_path, saved=None):
    from streamlit.testing.v1 import AppTest
    path = tmp_path / "eval_results.json"
    monkeypatch.setattr(evaluation, "RESULTS_FILE", path)
    if saved is not None:
        evaluation.save_results(saved)
    return AppTest.from_file(PAGE, default_timeout=30)


def test_page_without_saved_results_shows_a_helpful_message(monkeypatch, tmp_path):
    app = page(monkeypatch, tmp_path).run()
    assert not app.exception
    assert any("No saved results yet" in i.value for i in app.info)
    assert len(app.metric) == 0


def test_page_with_saved_results_shows_every_measure(monkeypatch, tmp_path):
    saved = evaluation.run(use_ai=False)
    app = page(monkeypatch, tmp_path, saved).run()
    assert not app.exception
    labels = [m.label for m in app.metric]
    assert "Quote validity" in labels and "False-confirm rate" in labels
    assert "Unclear / vague-term recall" in labels and "Missing-decision recall" in labels
    assert any("rules-only mode only" in w.value for w in app.warning)


def test_live_rules_only_check_button_works_without_a_key(monkeypatch, tmp_path):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    app = page(monkeypatch, tmp_path).run()
    app.button[0].click().run()
    assert not app.exception
    assert len(app.metric) == 6
    assert app.session_state["live_results"]["meta"]["requests"] == len(evaluation.load_testset())


def test_page_with_a_damaged_results_file_does_not_crash(monkeypatch, tmp_path):
    app = page(monkeypatch, tmp_path)
    (tmp_path / "eval_results.json").write_text("{broken", encoding="utf-8")
    app.run()
    assert not app.exception
    assert any("No saved results yet" in i.value for i in app.info)


def test_last_review_section_counts_verified_quotes(monkeypatch, tmp_path):
    text = "I need a modern website for my bakery. Deadline is 20 Dec."
    app = page(monkeypatch, tmp_path)
    app.session_state["text"] = text
    app.session_state["result"] = pipeline.review(text, use_ai=False)
    app.run()
    assert not app.exception
    metric = [m for m in app.metric if m.label.startswith("Quotes found")]
    assert metric and metric[0].value.split()[0] == metric[0].value.split()[2]
