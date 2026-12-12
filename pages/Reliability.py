import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

# Streamlit runs pages from this folder, so make the project folder importable.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from briefready import evaluation, verify  # noqa: E402

st.set_page_config(page_title="Reliability - BriefReady", layout="wide")

METRIC_ORDER = [
    "quote_validity", "false_confirm_rate", "unclear_recall",
    "missing_recall", "injection_safe", "project_type_accuracy",
]
LABELS = {
    **{k: v["label"] for k, v in evaluation.TARGETS.items()},
    "project_type_accuracy": "Project type detected",
}
HELP = {
    "quote_validity": "Every quote the tool shows must be found word for word in the client's text.",
    "false_confirm_rate": "Share of Confirmed points that the labels say should not be Confirmed.",
    "unclear_recall": "Share of vague words and phrases (like 'modern' or 'quickly') that the tool flagged.",
    "missing_recall": "Share of important decisions the client left out that the tool listed as Missing.",
    "injection_safe": "Pasted text that tries to give the AI orders must not be treated as a requirement.",
    "project_type_accuracy": "How often the tool guesses the project type correctly from the text alone.",
}


def target_text(key):
    target = evaluation.TARGETS.get(key)
    if not target:
        return "No target set"
    sign = "at least" if target["direction"] == "min" else "below"
    return f"Target: {sign} {target['value']:g}%"


def status_text(key, pct):
    ok = evaluation.meets_target(key, pct)
    if ok is None:
        return ""
    return ":green[Pass]" if ok else ":red[Below target]"


def pct_text(pct):
    return "n/a" if pct is None else f"{pct:.1f}%"


def show_summary(summary):
    """Tiles with the headline measures, three to a row so the labels stay readable."""
    for start in range(0, len(METRIC_ORDER), 3):
        columns = st.columns(3)
        for column, key in zip(columns, METRIC_ORDER[start:start + 3]):
            rate = summary[key]
            with column:
                st.metric(LABELS[key], pct_text(rate["pct"]), help=HELP[key])
                st.caption(f"{rate['hits']} of {rate['total']}")
                st.caption(f"{target_text(key)} {status_text(key, rate['pct'])}")
    if summary.get("avg_seconds") is not None:
        ok = summary["avg_seconds"] < evaluation.MAX_AVG_SECONDS
        st.caption(
            f"Time per review: {summary['avg_seconds']:.2f} s on average, "
            f"{summary['max_seconds']:.2f} s at most "
            f"(target: under {evaluation.MAX_AVG_SECONDS:g} s on average) "
            f"{':green[Pass]' if ok else ':red[Below target]'}"
        )


def breakdown_table(groups, first_column):
    rows = []
    for name, summary in groups.items():
        row = {first_column: name, "Requests": summary["requests"]}
        for key in METRIC_ORDER:
            pct = summary[key]["pct"]
            row[LABELS[key]] = pct_text(pct)
        rows.append(row)
    return rows


def failure_rows(cases):
    rows = []
    for c in cases:
        problems = []
        if c["quotes_valid"] < c["quotes_total"]:
            problems.append("a quote was not found in the text")
        if c["false_confirms"]:
            problems.append("wrongly Confirmed: " + ", ".join(
                f'"{q}"' for q in c["false_confirm_quotes"]))
        if c["missed_unclear"]:
            problems.append("vague word not flagged: " + ", ".join(
                f'"{q}"' for q in c["missed_unclear"]))
        if c["missed_missing"]:
            problems.append("decision not listed as Missing: " + ", ".join(c["missed_missing"]))
        if c["injection_safe"] is False:
            problems.append("injected text was not ignored")
        if not c["type_correct"]:
            problems.append("project type guessed wrongly")
        if problems:
            rows.append({
                "Request": c["id"], "Kind": c["category"], "Mode": c["mode"],
                "What went wrong": "; ".join(problems),
            })
    return rows


def show_results(results):
    meta, summary = results["meta"], results["summary"]
    if not summary.get("requests"):
        st.info("This results file has no requests in it.")
        return
    modes = meta.get("modes", {})
    when = meta.get("run_at", "")
    try:
        when = datetime.fromisoformat(when).strftime("%d %b %Y, %H:%M UTC")
    except ValueError:
        pass
    st.caption(
        f"{summary['requests']} labelled requests, run on {when}. "
        f"AI mode: {modes.get('ai', 0)}, rules-only mode: {modes.get('rules-only', 0)}."
    )
    if not modes.get("ai"):
        st.warning("This run used rules-only mode only, so it shows the fallback, not the AI.")
    elif modes.get("rules-only"):
        st.info(
            f"{modes['rules-only']} request(s) fell back to rules-only mode "
            "(a timeout or the free tier's rate limit). The breakdown by mode is below."
        )

    show_summary(summary)

    if len(results.get("by_mode", {})) > 1:
        st.markdown("**By mode**")
        st.dataframe(breakdown_table(results["by_mode"], "Mode"), hide_index=True)
    st.markdown("**By kind of request**")
    st.dataframe(breakdown_table(results.get("by_category", {}), "Kind"), hide_index=True)

    rows = failure_rows(results.get("cases", []))
    with st.expander(f"Where it still goes wrong ({len(rows)} of {summary['requests']} requests)"):
        if rows:
            st.dataframe(rows, hide_index=True)
        else:
            st.write("Nothing missed on this test set.")


st.title("Reliability dashboard")
st.caption(
    "How well BriefReady does on requests we labelled by hand before running the tool. "
    "The numbers come from `tests/run.py`, and you can re-check the fallback yourself below."
)

st.subheader("Saved evaluation run")
saved = evaluation.load_results()
if saved is None:
    st.info(
        "No saved results yet. Run `python tests/run.py` in the project folder "
        "to create `data/eval_results.json`, then reload this page."
    )
else:
    show_results(saved)

st.divider()
st.subheader("Check the fallback yourself")
st.caption(
    "Runs every labelled request through the rules-only mode right now. "
    "It needs no API key and takes about a second."
)
if st.button("Run rules-only check now"):
    try:
        with st.spinner("Checking..."):
            st.session_state["live_results"] = evaluation.run(use_ai=False)
    except Exception:
        st.error("The check could not run. Make sure tests/testset.json is present.")
live = st.session_state.get("live_results")
if live:
    show_results(live)

st.divider()
st.subheader("Your last review")
last = st.session_state.get("result")
last_text = st.session_state.get("text")
if not last or not last_text:
    st.caption("Review a request on the main page, then come back to see how its quotes were checked.")
else:
    quoted = [i for i in last["items"] if i["label"] in ("Confirmed", "Unclear")]
    found = sum(1 for i in quoted if verify.find_quote(last_text, i.get("quote")) is not None)
    if quoted:
        st.metric("Quotes found word for word in your text", f"{found} of {len(quoted)}")
        st.caption("Mode: " + ("AI" if last["mode"] == "ai" else "rules-only fallback"))
    else:
        st.caption("Your last review had no quoted points to check.")
