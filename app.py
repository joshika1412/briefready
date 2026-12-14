import copy
import html
import json
import time
from pathlib import Path

import streamlit as st

from briefready import missing
from briefready import styles as style_picker
from briefready.edits import apply_edits
from briefready.pipeline import review

MAX_CHARS = 5000
CHOSEN = "chosen by the client"
USER = "user-provided"
CATEGORIES = ["deliverable", "feature", "constraint", "date", "responsibility", "style"]

COLORS = {
    "Confirmed": "#bfe8c3",
    "Unclear": "#ffe9a8",
    "Missing": "#f4c2c2",
    "user-provided": "#cfe0ff",
    "chosen by the client": "#e3d1ff",
}

def safe(value):
    # Streamlit treats $...$ as math, which garbles "$15 per script ... $800"
    return str(value or "").replace("$", r"\$")

SAMPLES_FILE = Path(__file__).resolve().parent / "data" / "sample_requests.json"

CSS = """
<style>
.br-card{border:1px solid rgba(128,128,128,.3);border-radius:14px;padding:18px 22px;
  background:rgba(128,128,128,.06);margin:6px 0 14px}
.br-card h4{margin:0 0 10px;font-size:1.05rem}
.br-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}
.br-step{border-left:4px solid #5b8def;padding:2px 0 2px 12px;font-size:.93rem}
.br-step b{display:block;margin-bottom:2px}
.br-chip{display:inline-block;border-radius:999px;padding:1px 10px;margin:0 4px 2px 0;
  font-size:.82rem;color:#222;font-weight:600}
.br-note{margin-top:12px;font-size:.92rem}
.br-empty{border:2px dashed rgba(128,128,128,.4);border-radius:14px;padding:22px;
  text-align:center;margin-top:16px}
</style>
"""


def chip(label, text=None):
    return f'<span class="br-chip" style="background:{COLORS[label]}">{text or label}</span>'


HOW_TO = (
    '<div class="br-card"><h4>How to use BriefReady</h4><div class="br-steps">'
    '<div class="br-step"><b>1. Paste</b>Paste the message your client sent you.</div>'
    '<div class="br-step"><b>2. Review</b>Press <i>Review request</i> and wait a few seconds.</div>'
    '<div class="br-step"><b>3. Check and copy</b>Read the points, pick a style card if one appears, '
    "then copy the brief or the questions to send.</div></div>"
    '<div class="br-note">'
    + chip("Confirmed", "Confirmed: the client clearly said it")
    + chip("Unclear", "Unclear: vague wording, needs a question")
    + chip("Missing", "Missing: not mentioned at all")
    + "</div></div>"
)


def load_samples():
    try:
        with open(SAMPLES_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return [s for s in data if s.get("text")]
    except (OSError, ValueError):
        return []


def highlight(text, items, selected_id):
    # Wrap the chosen quote in <mark>, using its start and end positions.
    spans = []
    for it in items:
        if it["id"] == selected_id and it.get("start") is not None and it.get("quote"):
            if text[it["start"]:it["end"]].lower() == it["quote"].lower():
                spans.append((it["start"], it["end"], it["label"]))

    spans.sort()
    out, pos = "", 0
    for start, end, label in spans:
        out += html.escape(text[pos:start])
        out += f'<mark style="background:{COLORS.get(label, "#eee")}">{html.escape(text[start:end])}</mark>'
        pos = end
    out += html.escape(text[pos:])
    return out.replace("$", "&#36;").replace("\n", "<br>")


def fill_boxes(result):
    """Put the draft brief, checklist and questions into the editable boxes."""
    st.session_state["brief_text"] = result["briefText"]
    st.session_state["checklist_text"] = "\n".join(f"- {c}" for c in result["checklist"])
    questions = sorted(result["questions"], key=lambda q: q["priority"])
    st.session_state["questions_text"] = "\n".join(
        f"{i}. {q['text']}" for i, q in enumerate(questions, 1)
    )


# ---- button callbacks (they run before the page redraws, so keys can be set) ----

def use_example(sample):
    st.session_state["request_text"] = sample["text"]
    st.session_state["hint"] = (sample["text"], sample.get("projectTypeHint"))


def pick_style(item_id, style_id):
    new = style_picker.apply_style(st.session_state["result"], item_id, style_id)
    st.session_state["result"] = new
    fill_boxes(new)


def skip_styles(item_ids):
    new = st.session_state["result"]
    for item_id in item_ids:
        new = style_picker.skip_style(new, item_id)
    st.session_state["result"] = new


def show_in_text(item_id):
    st.session_state["selected"] = item_id


# ---- editing (improvement 3): no AI call, the brief is rebuilt by code ----

def run_edits(edits):
    new = apply_edits(st.session_state["result"], edits, st.session_state["text"])
    st.session_state["result"] = new
    st.session_state["edit_errors"] = new.get("editErrors", [])
    st.session_state["edit_version"] = st.session_state.get("edit_version", 0) + 1
    st.session_state["selected"] = None
    fill_boxes(new)


def save_point(item_id, key):
    point = st.session_state.get(key, "")
    run_edits([{"type": "edit", "targetId": item_id, "newPoint": point, "newQuote": point}])


def delete_point(item_id):
    run_edits([{"type": "delete", "targetId": item_id}])


def confirm_point(item_id, key_point, key_cat, decision_id):
    run_edits([{
        "type": "promote_unclear", "targetId": item_id,
        "newPoint": st.session_state.get(key_point, ""),
        "category": st.session_state.get(key_cat),
        "decisionId": decision_id,
    }])


def add_point(key_point, key_cat, key_dec, decisions):
    point = st.session_state.get(key_point, "")
    run_edits([{
        "type": "add", "point": point, "quote": point,
        "category": st.session_state.get(key_cat),
        "decisionId": decisions.get(st.session_state.get(key_dec)),
    }])


def undo_edits():
    original = st.session_state.get("original_result")
    if original:
        st.session_state["result"] = copy.deepcopy(original)
        st.session_state["edit_errors"] = []
        st.session_state["edit_version"] = st.session_state.get("edit_version", 0) + 1
        fill_boxes(original)



def edit_controls(it):
    version = st.session_state.get("edit_version", 0)
    label = it["label"]
    if label == USER:
        st.caption("Written by you. This is not a quote from the client.")
    if label in ("Confirmed", USER):
        with st.expander("Edit or delete this point", expanded=False):
            key = f"ep_{it['id']}_{version}"
            st.text_input("Point", value=it.get("point", ""), key=key, max_chars=300)
            st.caption(
                "If your wording is not in the client's message, the point is "
                "labelled user-provided."
            )
            left, right = st.columns(2)
            left.button(
                "Save change", key=f"save_{it['id']}_{version}",
                on_click=save_point, args=(it["id"], key),
            )
            right.button(
                "Delete point", key=f"del_{it['id']}_{version}",
                on_click=delete_point, args=(it["id"],),
            )
    elif label == "Unclear":
        with st.expander("Confirm this point yourself", expanded=False):
            key_point = f"cp_{it['id']}_{version}"
            key_cat = f"cc_{it['id']}_{version}"
            st.text_input("What was decided?", value=it.get("point", ""), key=key_point, max_chars=300)
            st.selectbox("Type", CATEGORIES, index=CATEGORIES.index("constraint"), key=key_cat)
            st.button(
                "Confirm (user-provided)", key=f"conf_{it['id']}_{version}",
                on_click=confirm_point,
                args=(it["id"], key_point, key_cat, it.get("decisionId")),
            )


def add_controls(result):
    version = st.session_state.get("edit_version", 0)
    decisions = {d["name"]: d["id"] for d in missing.decisions_for(result["projectType"])}
    with st.expander("Add a point the client agreed to", expanded=True):
        key_point = f"ap_{version}"
        key_cat = f"ac_{version}"
        key_dec = f"ad_{version}"
        st.text_input("Point", key=key_point, max_chars=300)
        st.selectbox("Type", CATEGORIES, index=CATEGORIES.index("constraint"), key=key_cat)
        st.selectbox("Which open decision does it answer?", ["(none)"] + list(decisions), key=key_dec)
        st.button(
            "Add point", key=f"add_{version}",
            on_click=add_point, args=(key_point, key_cat, key_dec, decisions),
        )
    st.button(
        "Undo all my edits", key=f"undo_{version}", on_click=undo_edits,
        disabled=not result.get("edited"),
    )


# ---- page ----

st.set_page_config(page_title="BriefReady", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.title("BriefReady")
st.markdown(
    "**Freelancers: paste a client's message and get a brief, a checklist and the "
    "questions to ask before you start.**"
)
st.caption("AI-assisted draft. Review before sending to the client.")
st.caption(
    "We do not store requests, but the text is sent to an AI provider to be "
    "processed. Do not paste personal or confidential data."
)
st.markdown(HOW_TO, unsafe_allow_html=True)
try:
    st.page_link(
        "pages/Reliability.py",
        label="How reliable is BriefReady? See the test results (Reliability page)",
    )
except Exception:
    st.caption("How reliable is BriefReady? Open the Reliability page from the sidebar on the left.")

samples = load_samples()
if samples:
    st.caption("Try an example:")
    cols = st.columns(len(samples))
    for col, sample in zip(cols, samples):
        col.button(
            sample["label"], key=f"example_{sample['id']}",
            on_click=use_example, args=(sample,), width="stretch",
        )

text = st.text_area(
    "Paste the client's request", key="request_text", height=150, max_chars=MAX_CHARS
)
st.caption(f"{len(text)} / {MAX_CHARS} characters")

if st.button("Review request", type="primary"):
    if not text.strip():
        st.session_state["result"] = None
        st.warning("Please paste a client request first, or click an example above.")
    else:
        hint_text, hint = st.session_state.get("hint", (None, None))
        project_type = hint if hint_text == text else None
        try:
            with st.spinner("Reviewing your request..."):
                review_start = time.perf_counter()
                result = review(text, project_type=project_type)
                print(f"[TIMING] Full review: {time.perf_counter() - review_start:.2f}s")
        except Exception:
            st.error("Something went wrong while reviewing. Please try again.")
        else:
            if len(text) >= MAX_CHARS:
                st.info(f"Limit reached: only the first {MAX_CHARS} characters are used.")
            st.session_state["text"] = text
            st.session_state["result"] = result
            st.session_state["selected"] = None
            st.session_state["original_result"] = copy.deepcopy(result)
            st.session_state["edit_errors"] = []
            st.session_state["edit_version"] = 0
            fill_boxes(result)

result = st.session_state.get("result")
if result:
    text = st.session_state["text"]
    items = result["items"]
    st.info(f"Detected project type: {result['projectType'].capitalize()}")
    for error in st.session_state.get("edit_errors", []):
        st.warning(error)

    if result["mode"] == "rules-only":
        st.warning(
            "AI unavailable, showing rules-only results. Vague words and missing "
            "decisions are still checked, but fewer points are Confirmed."
        )
        if result.get("aiError"):
            st.caption("The AI step didn't respond, so only the rule-based checks ran. You can try again.")
    if result.get("truncated"):
        st.info(f"Only the first {MAX_CHARS} characters of the request were used.")

    left, right = st.columns(2)

    with left:
        st.subheader("Original request")
        st.markdown(
            highlight(text, items, st.session_state.get("selected")),
            unsafe_allow_html=True,
        )

    with right:
        st.subheader("Review")
        st.info(
            "You can change any point: use Edit or delete under a Confirmed card, "
            "Confirm this point yourself under an Unclear card, or Add a point "
            "below the cards. The brief updates instantly."
        )
        for it in items:
            with st.container(border=True):
                st.markdown(f"**{it['label']}**: {safe(it.get('point'))}")
                if it.get("quote"):
                    st.write(f"Quote: “{safe(it['quote'])}”")
                if it.get("reason"):
                    st.write(f"Why: {safe(it['reason'])}")
                if it.get("question"):
                    st.write(f"Ask: {safe(it['question'])}")
                if it.get("quote") and st.button("Show in text", key=f"show_{it['id']}"):
                    st.session_state["selected"] = it["id"]
                    st.rerun()
                edit_controls(it)

    # ---- style picker (improvement 1) ----
    all_styles = style_picker.load_styles()
    pending = style_picker.pending_style_items(result) if all_styles else []
    if pending:
        st.divider()
        st.subheader("Pick a visual style")
        business = style_picker.detect_business(text)
        words = ", ".join(f"“{i['quote']}”" for i in pending)
        st.markdown(
            f"The client used vague style words: **{words}**. "
            "Instead of guessing, let the client pick a look."
        )
        st.caption(
            "How it works: each card is a small website preview in one style "
            "(colours, fonts and layout feel). Show the cards to the client and press "
            "Choose on the one they like. The brief then states that style as "
            "“chosen by the client”. These are style previews, not finished designs. "
            "Press Skip to leave the style as To be confirmed."
        )
        st.caption(f"Previews shown for: {business['label']}")
        st.markdown(style_picker.font_import_css(all_styles), unsafe_allow_html=True)
        first = pending[0]
        match, rest = style_picker.rank(pending, all_styles)

        def card_row(group):
            for start in range(0, len(group), 3):
                cols = st.columns(3)
                for col, style in zip(cols, group[start:start + 3]):
                    with col:
                        image = style_picker.preview_path(style, business)
                        if image:
                            st.image(str(image), width="stretch")
                        else:
                            st.markdown(
                                style_picker.mockup_html(style, business),
                                unsafe_allow_html=True,
                            )
                        st.markdown(f"**{style['name']}**")
                        st.caption(style.get("feel", ""))
                        st.button(
                            "Choose this", key=f"pick_{first['id']}_{style['id']}",
                            on_click=pick_style, args=(first["id"], style["id"]),
                        )

        ranked = match + rest
        imaged = [s for s in ranked if style_picker.preview_path(s, business)]
        if imaged:
            others = [s for s in ranked if s not in imaged]
            st.markdown(f"**Example websites for a {business['label'].lower()}**")
            st.caption("AI-generated example images, made in advance.")
            card_row(imaged)
            if others:
                with st.expander("More styles", expanded=False):
                    card_row(others)
        else:
            if match:
                st.markdown("**Closest to what the client wrote**")
                card_row(match)
            if rest:
                with st.expander("More styles" if match else "Styles", expanded=not match):
                    card_row(rest)
        st.button(
            "Skip, decide later", key="skip_styles",
            on_click=skip_styles, args=([i["id"] for i in pending],),
        )

    add_controls(result)

    st.divider()

    st.subheader("Draft brief")
    st.caption("Built from Confirmed points only. Edit anything, then copy.")
    brief = st.text_area("Brief", key="brief_text", height=200)
    st.caption("Copy version (use the copy icon at the top right of the box):")
    st.code(brief, language=None)

    st.subheader("Deliverables checklist")
    checklist = st.text_area("Checklist", key="checklist_text", height=120)
    st.code(checklist, language=None)

    st.subheader("Questions for the client")
    st.caption("Most important first.")
    questions_text = st.text_area("Questions", key="questions_text", height=160)
    st.code(questions_text, language=None)
else:
    st.markdown(
        '<div class="br-empty">Nothing reviewed yet.<br>Paste a client request above '
        "or click an example, then press <b>Review request</b>.</div>",
        unsafe_allow_html=True,
    )