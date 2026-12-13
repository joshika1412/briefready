"""Runs Prajna's edit scenarios against apply_edits, with the AI switched off."""
import json
from pathlib import Path

import pytest

from briefready import edits, extract

SCENARIOS = json.loads(
    (Path(__file__).resolve().parent / "edit_scenarios.json").read_text(encoding="utf-8")
)
KEPT = ("Confirmed", "user-provided", "chosen by the client")


def _ai_forbidden(*args, **kwargs):
    raise AssertionError("An AI call was made during an edit")


def _run(scenario):
    action = scenario["action"]
    return edits.apply_edits(scenario["startingResult"], action, scenario["inputText"])


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setattr(extract, "extract_points", _ai_forbidden)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s["id"] for s in SCENARIOS])
def test_scenario(scenario):
    result = _run(scenario)
    exp = scenario["expected"]
    brief = result["briefText"]
    items = result["items"]
    kept = [i for i in items if i["label"] in KEPT]
    missing_ids = {i["decisionId"] for i in items if i["label"] == "Missing"}

    # Nothing in the brief may be unverified and unlabelled.
    assert all(i["label"] != "Confirmed" or i.get("quote") for i in items)
    assert all(i["label"] in KEPT + ("Unclear", "Missing") for i in items)

    if "verificationStatus" in exp:
        assert any(i.get("verificationStatus") == exp["verificationStatus"] for i in items)
    if exp.get("label"):
        assert any(i["label"] == exp["label"] for i in items)
    if "briefContains" in exp:
        assert exp["briefContains"] in brief
    for text in exp.get("briefContainsAll", []):
        assert text in brief
    if "briefNotContains" in exp:
        assert exp["briefNotContains"] not in brief
    for decision in exp.get("missingDecisionIdsIncludes", []):
        assert decision in missing_ids
    for decision in exp.get("missingDecisionIdsExcludes", []):
        assert decision not in missing_ids
    if "confirmedCount" in exp:
        assert len(kept) == exp["confirmedCount"]
    if exp.get("briefAllSectionsToBeConfirmed"):
        assert all(line.endswith("To be confirmed.") for line in brief.splitlines())
    if "briefStyleSection" in exp:
        style = [l for l in brief.splitlines() if l.startswith("Style:")][0]
        assert exp["briefStyleSection"] in style
    if "unclearStillContains" in exp:
        assert any(
            i["label"] == "Unclear" and exp["unclearStillContains"] in (i.get("quote") or "").lower()
            for i in items
        )
    if "category" in exp:
        assert any(i.get("category") == exp["category"] and i["label"] in KEPT for i in items)
    if exp.get("noBlankBulletInBrief"):
        assert "- ." not in brief and ": ." not in brief
        assert all(i["point"].strip() for i in kept)
    if exp.get("errorHandledGracefully"):
        assert result["editErrors"]
    assert exp.get("unlabelledUnverifiedCount", 0) == 0


def test_input_is_not_changed():
    scenario = SCENARIOS[0]
    before = json.dumps(scenario["startingResult"], sort_keys=True)
    _run(scenario)
    assert json.dumps(scenario["startingResult"], sort_keys=True) == before


def test_bad_input_never_crashes():
    start = SCENARIOS[0]["startingResult"]
    for bad in (None, 5, "x", [None], [{"type": "nope"}], [{"type": "edit"}],
                [{"type": "delete", "targetId": "zzz"}], [{"type": "select_style", "styleId": "nope"}]):
        out = edits.apply_edits(start, bad, "text")
        assert "briefText" in out
