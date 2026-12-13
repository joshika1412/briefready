import html
import time

import streamlit as st

from briefready import brief, styles
from briefready.pipeline import review

MAX_CHARS = 5000
COLORS = {"Confirmed": "#bfe8c3", "Unclear": "#ffe9a8", "Missing": "#f4c2c2"}


def highlight(text, items, selected_id):
    spans = []
    for item in items:
        if item["id"] == selected_id and item.get("start") is not None:
            start, end = item["start"], item["end"]
            quote = item.get("quote") or ""
            if text[start:end].lower() == quote.lower():
                spans.append((start, end, item["label"]))
    spans.sort()
    out, pos = "", 0
    for start, end, label in spans:
        if start < pos:
            continue
        out += html.escape(text[pos:start])
        out += f'<mark style="background:{COLORS.get(label, "#e5e7eb")}">{html.escape(text[start:end])}</mark>'
        pos = end
    out += html.escape(text[pos:])
    return out.replace("\n", "<br>")


def apply_style(style_id, item_id):
    result = st.session_state.get("result")
    if not result:
        return
    style = styles.get_style(style_id)
    if not style:
        return
    selected = next((item for item in result["items"] if item["id"] == item_id), None)
    if not selected:
        return
    styles.choose_style_item(selected, style)
    built = brief.build(result["items"])
    result["briefText"] = built["briefText"]
    result["checklist"] = built["checklist"]
    result["questions"] = built["questions"]
    st.session_state["result"] = result
    st.session_state["brief_text"] = result["briefText"]
    st.session_state["checklist_text"] = "\n".join(f"- {entry}" for entry in result["checklist"])
    ordered_questions = sorted(result["questions"], key=lambda question: question["priority"])
    st.session_state["questions_text"] = "\n".join(
        f"{index}. {question['text']}" for index, question in enumerate(ordered_questions, 1)
    )
    st.session_state["selected"] = None


def load_examples():
    import json
    from pathlib import Path
    path = Path(__file__).resolve().parent / "data" / "sample_requests.json"
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


st.set_page_config(page_title="BriefReady", layout="wide")
st.title("BriefReady")
st.caption("AI-assisted draft. Review before sending to the client.")
st.caption(
    "We do not store requests, but the text is sent to an AI provider to be processed. "
    "Do not paste personal or confidential data."
)

with st.container(border=True):
    st.subheader("How to use BriefReady")
    st.markdown(
        "1. **Paste** the client's request (or try an example).\n"
        "2. **Review** what is Confirmed, Unclear, or Missing.\n"
        "3. **Choose a style** if the client used a vague visual term, then edit and copy the brief."
    )
    st.markdown(
        '<span style="background:#bfe8c3;padding:3px 8px;border-radius:5px;">Confirmed</span> '
        '<span style="background:#ffe9a8;padding:3px 8px;border-radius:5px;">Unclear</span> '
        '<span style="background:#f4c2c2;padding:3px 8px;border-radius:5px;">Missing</span>',
        unsafe_allow_html=True,
    )

examples = load_examples()
st.markdown("**Try an example**")
example_cols = st.columns(4)
for index, example in enumerate(examples):
    if example_cols[index % 4].button(example["label"], key=f"example_{example['id']}"):
        st.session_state["request_text"] = example["text"]
        st.session_state["result"] = None
        st.rerun()

request_text = st.text_area(
    "Paste the client's request",
    height=150,
    max_chars=MAX_CHARS,
    key="request_text",
)
st.caption(f"{len(request_text)} / {MAX_CHARS} characters")

if st.button("Review request", type="primary"):
    if not request_text.strip():
        st.warning("Please paste a request first.")
    else:
        request_text = request_text[:MAX_CHARS]
        try:
            with st.spinner("Reviewing your request..."):
                started = time.perf_counter()
                result = review(request_text)
                print(f"[TIMING] Full review: {time.perf_counter() - started:.2f}s")
        except Exception:
            st.error("Something went wrong while reviewing. Please try again.")
        else:
            st.session_state["text"] = request_text
            st.session_state["result"] = result
            st.session_state["selected"] = None
            st.session_state["brief_text"] = result["briefText"]
            st.session_state["checklist_text"] = "\n".join(
                f"- {entry}" for entry in result["checklist"]
            )
            ordered_questions = sorted(result["questions"], key=lambda question: question["priority"])
            st.session_state["questions_text"] = "\n".join(
                f"{index}. {question['text']}" for index, question in enumerate(ordered_questions, 1)
            )

result = st.session_state.get("result")
if result:
    original = st.session_state.get("text", "")
    items = result["items"]
    st.info(f"Detected project type: {result['projectType'].capitalize()}")
    if result.get("truncated"):
        st.warning(f"The request exceeded {MAX_CHARS} characters and was shortened.")
    if result["mode"] == "rules-only":
        st.warning("AI unavailable, showing rules-only results.")
        st.caption(result.get("aiError", ""))

    left, right = st.columns(2)
    with left:
        st.subheader("Original request")
        st.markdown(highlight(original, items, st.session_state.get("selected")),
                    unsafe_allow_html=True)

    with right:
        st.subheader("Review")
        for item in items:
            with st.container(border=True):
                st.markdown(f"**{item['label']}**: {item['point']}")
                if item.get("quote"):
                    st.write(f"Quote: “{item['quote']}”")
                if item.get("reason"):
                    st.write(f"Why: {item['reason']}")
                if item.get("question"):
                    st.write(f"Ask: {item['question']}")
                if item.get("quote") and item.get("start") is not None:
                    if st.button("Show in text", key=f"show_{item['id']}"):
                        st.session_state["selected"] = item["id"]
                        st.rerun()

    style_items = [
        item for item in items
        if item.get("label") == "Unclear" and item.get("decisionId") == "style_refs"
    ]
    if style_items:
        st.divider()
        st.subheader("Choose a visual style")
        st.caption(
            "The client used a subjective style word. Pick the closest direction to turn it into "
            "a confirmed choice, or leave it unconfirmed for the client to decide."
        )
        all_styles = styles.load_styles()
        for style_item in style_items:
            with st.container(border=True):
                st.markdown(f"**Style reference needed:** {style_item.get('quote') or style_item['point']}")
                cards = st.columns(2)
                for style_index, style in enumerate(all_styles):
                    with cards[style_index % 2]:
                        st.markdown(f"**{style['name']}** · {style.get('tier', 'core').title()}")
                        st.markdown(styles.swatch_html(style), unsafe_allow_html=True)
                        st.caption("Best for: " + ", ".join(style.get("bestFor", [])))
                        if st.button("Choose this style", key=f"choose_{style_item['id']}_{style['id']}"):
                            apply_style(style["id"], style_item["id"])
                            st.rerun()
                st.caption("Skip for now: the style remains Unclear and is not added to the confirmed brief.")

    st.divider()
    st.subheader("Draft brief")
    st.caption("Built from Confirmed points only. Edit anything, then copy.")
    brief_text = st.text_area("Brief", key="brief_text", height=200)
    st.code(brief_text, language=None)

    st.subheader("Deliverables checklist")
    checklist_text = st.text_area("Checklist", key="checklist_text", height=120)
    st.code(checklist_text, language=None)

    st.subheader("Questions for the client")
    st.caption("Most important first.")
    questions_text = st.text_area("Questions", key="questions_text", height=160)
    st.code(questions_text, language=None)
