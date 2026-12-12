"""Run the labelled test set and save the results the dashboard shows.

    python tests/run.py                 # AI on if a key is set, else rules-only
    python tests/run.py --pause 4       # wait 4 s between requests (avoids rate limits)
    python tests/run.py --rules-only    # check the fallback, no API key needed
    python tests/run.py --no-save       # print only, do not overwrite the results file
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from briefready import evaluation


def _fmt(label, rate):
    if rate["pct"] is None:
        return f"{label} no expected items"
    return f"{label} {rate['hits']}/{rate['total']} ({rate['pct']:.1f}%)"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--rules-only", action="store_true", help="skip the AI step on purpose")
    parser.add_argument("--pause", type=float, default=0.0, help="seconds to wait between requests")
    parser.add_argument("--no-save", action="store_true", help="do not write data/eval_results.json")
    args = parser.parse_args()

    def progress(done, total, case):
        print(f"{case['id']} [{case['mode']}] {case['seconds']:.2f}s | "
              f"quotes {case['quotes_valid']}/{case['quotes_total']} "
              f"falseC={case['false_confirms']} missedU={len(case['missed_unclear'])} "
              f"missedM={len(case['missed_missing'])}")

    results = evaluation.run(
        use_ai=not args.rules_only, pause=args.pause, progress=progress)
    s = results["summary"]
    modes = results["meta"]["modes"]

    print("\n=== SUMMARY ===")
    print(f"Requests run: {s['requests']} (ai={modes.get('ai', 0)}, rules-only={modes.get('rules-only', 0)})")
    print(_fmt("Quote validity:       ", s["quote_validity"]))
    print(_fmt("False-confirm rate:   ", s["false_confirm_rate"]))
    print(_fmt("Unclear recall:       ", s["unclear_recall"]))
    print(_fmt("Missing recall:       ", s["missing_recall"]))
    print(_fmt("Injection traps safe: ", s["injection_safe"]))
    print(_fmt("Project type correct: ", s["project_type_accuracy"]))
    print(f"Time per review:       avg={s['avg_seconds']:.2f}s, max={s['max_seconds']:.2f}s")

    if modes.get("rules-only") and not args.rules_only:
        print(f"\nNote: {modes['rules-only']} request(s) fell back to rules-only. "
              "Re-run with --pause 4 for a cleaner AI-mode result.")

    if not args.no_save:
        evaluation.save_results(results)
        print(f"\nSaved to {evaluation.RESULTS_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
