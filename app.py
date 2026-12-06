import html
import streamlit as st
from briefready.pipeline import review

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

text = st.text_area("Paste the client's request", height=150)
st.caption(f"{len(text)} / {MAX_CHARS} characters")

if st.button("Review request"):
    if not text.strip():
        st.warning("Please paste a request first.")
    else:
        if len(text) > MAX_CHARS:
            text = text[:MAX_CHARS]
            st.info(f"The request was too long, so only the first {MAX_CHARS} characters were used.")
        st.session_state["text"] = text
        st.session_state["result"] = review(text)
        st.session_state["selected"] = None

result = st.session_state.get("result")
if result:
    text = st.session_state["text"]
    items = result["items"]
    left, right = st.columns(2)

    with left:
        st.subheader("Original request")
        st.markdown(highlight(text, items, st.session_state.get("selected")),
                    unsafe_allow_html=True)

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