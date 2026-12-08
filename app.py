import html
import streamlit as st
from briefready.pipeline import review
import time

MAX_CHARS = 5000
COLORS = {"Confirmed": "#bfe8c3", "Unclear": "#ffe9a8", "Missing": "#f4c2c2"}


def highlight(text, items, selected_id):
    # Wrap the chosen quote in <mark>, using its start and end positions.
    spans = []
    for it in items:
        if it["id"] == selected_id and it["start"] is not None:
            if text[it["start"]:it["end"]].lower() == it["quote"].lower():
                spans.append((it["start"], it["end"], it["label"]))
    spans.sort()
    out, pos = "", 0
    for start, end, label in spans:
        out += html.escape(text[pos:start])
        out += f'<mark style="background:{COLORS[label]}">{html.escape(text[start:end])}</mark>'
        pos = end
    out += html.escape(text[pos:])
    return out.replace("\n", "<br>")


st.set_page_config(page_title="BriefReady", layout="wide")
st.title("BriefReady")
st.caption("AI-assisted draft. Review before sending to the client.")
st.caption(
    "We do not store requests, but the text is sent to an AI provider to be "
    "processed. Do not paste personal or confidential data."
)

text = st.text_area(
    "Paste the client's request",
    height=150,
    max_chars=MAX_CHARS,
)
st.caption(f"{len(text)} / {MAX_CHARS} characters")

if st.button("Review request"):
    if not text.strip():
        st.warning("Please paste a request first.")
    else:
        if len(text) > MAX_CHARS:
            text = text[:MAX_CHARS]
            st.info(f"The request was too long, so only the first {MAX_CHARS} characters were used.")
        try:
            with st.spinner("Reviewing your request..."):
                review_start = time.perf_counter()
                result = review(text)
                print(
                    f"[TIMING] Full review: "
                    f"{time.perf_counter() - review_start:.2f}s"
                )
        except Exception:
            st.error("Something went wrong while reviewing. Please try again.")
        else:
            st.session_state["text"] = text
            st.session_state["result"] = result
            st.session_state["selected"] = None
            # Fill the editable boxes with the new draft
            st.session_state["brief_text"] = result["briefText"]
            st.session_state["checklist_text"] = "\n".join(
                f"- {c}" for c in result["checklist"]
            )
            questions = sorted(result["questions"], key=lambda q: q["priority"])
            st.session_state["questions_text"] = "\n".join(
                f"{i}. {q['text']}" for i, q in enumerate(questions, 1)
            )

result = st.session_state.get("result")
if result:
    text = st.session_state["text"]
    items = result["items"]
    st.caption(
        f"Detected project type: {result['projectType'].capitalize()}"
    )

    if result["mode"] == "rules-only":
        st.warning("AI unavailable, showing rules-only results.")
        st.caption(result.get("aiError", ""))

    left, right = st.columns(2)

    with left:
        st.subheader("Original request")
        st.markdown(
            highlight(text, items, st.session_state.get("selected")),
            unsafe_allow_html=True,
        )

    with right:
        st.subheader("Review")
        for it in items:
            with st.container(border=True):
                st.markdown(f"**{it['label']}**: {it['point']}")
                if it["quote"]:
                    st.write(f"Quote: “{it['quote']}”")
                if it["reason"]:
                    st.write(f"Why: {it['reason']}")
                if it["question"]:
                    st.write(f"Ask: {it['question']}")
                if it["quote"] and st.button("Show in text", key=f"show_{it['id']}"):
                    st.session_state["selected"] = it["id"]
                    st.rerun()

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