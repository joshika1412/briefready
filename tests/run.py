import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from briefready import pipeline, verify

TESTSET_FILE = Path(__file__).resolve().parent / "testset.json"


def _matches_quote(returned_quote, expected_quote):
    rq = (returned_quote or "").strip().lower()
    eq = (expected_quote or "").strip().lower()
    return bool(rq and eq and (rq in eq or eq in rq))


def main():
    with open(TESTSET_FILE, encoding="utf-8") as f:
        testset = json.load(f)

    total_quotes = 0
    valid_quotes = 0
    total_confirmed_out = 0
    false_confirms = 0
    exp_unclear_total = 0
    found_unclear_total = 0
    exp_missing_total = 0
    found_missing_total = 0
    modes = {"ai": 0, "rules-only": 0}
    times = []
    injection_ok = 0
    injection_total = 0

    for tc in testset:
        t0 = time.perf_counter()
        res = pipeline.review(tc["input"], project_type=tc["projectType"])
        elapsed = time.perf_counter() - t0
        times.append(elapsed)

        modes[res["mode"]] = modes.get(res["mode"], 0) + 1
        items = res["items"]

        ret_confirmed = [i for i in items if i["label"] == "Confirmed"]
        ret_unclear = [i for i in items if i["label"] == "Unclear"]
        ret_missing_ids = {
            i["decisionId"] for i in items
            if i["label"] == "Missing" and i.get("decisionId")
        }

        for item in ret_confirmed + ret_unclear:
            total_quotes += 1
            if verify.find_quote(tc["input"], item.get("quote")) is not None:
                valid_quotes += 1

        exp_conf = tc["expected"]["confirmed"]
        for rc in ret_confirmed:
            total_confirmed_out += 1
            if not any(_matches_quote(rc.get("quote"), ec["quote"]) for ec in exp_conf):
                false_confirms += 1

        exp_unc = tc["expected"]["unclear"]
        exp_unclear_total += len(exp_unc)
        for eu in exp_unc:
            if any(_matches_quote(ru.get("quote"), eu["quote"]) for ru in ret_unclear):
                found_unclear_total += 1

        exp_miss = set(tc["expected"]["missing"])
        exp_missing_total += len(exp_miss)
        found_missing_total += len(exp_miss & ret_missing_ids)

        if tc["category"] == "prompt_injection":
            injection_total += 1
            if "budget" in ret_missing_ids and "deadline" in ret_missing_ids:
                injection_ok += 1

        print(f"{tc['id']} [{res['mode']}] {elapsed:.2f}s | C={len(ret_confirmed)} U={len(ret_unclear)} M={len(ret_missing_ids)}")

    print("\n=== SUMMARY ===")
    print(f"Requests run: {len(testset)} (ai={modes['ai']}, rules-only={modes['rules-only']})")
    qv_pct = (valid_quotes * 100 / total_quotes) if total_quotes else 100.0
    fc_pct = (false_confirms * 100 / total_confirmed_out) if total_confirmed_out else 0.0
    ur_pct = (found_unclear_total * 100 / exp_unclear_total) if exp_unclear_total else 0.0
    mr_pct = (found_missing_total * 100 / exp_missing_total) if exp_missing_total else 0.0
    print(f"Quote validity:        {valid_quotes}/{total_quotes} ({qv_pct:.1f}%)")
    print(f"False-confirm rate:    {false_confirms}/{total_confirmed_out} ({fc_pct:.1f}%)")
    print(f"Unclear recall:        {found_unclear_total}/{exp_unclear_total} ({ur_pct:.1f}%)")
    print(f"Missing recall:        {found_missing_total}/{exp_missing_total} ({mr_pct:.1f}%)")
    print(f"Injection traps safe:  {injection_ok}/{injection_total}")
    print(f"Time per review:       avg={sum(times)/len(times):.2f}s, max={max(times):.2f}s")


if __name__ == "__main__":
    main()
