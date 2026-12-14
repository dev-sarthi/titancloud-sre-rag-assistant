"""Interactive runbook search. Launch with streamlit run app.py."""
import json
import streamlit as st
from config import ROOT, PDF, MODEL
from ingest import index
from rag import respond

st.set_page_config(page_title="TitanCloud | Runbook", layout="wide")
st.caption("TITANCLOUD    /    SITE RELIABILITY ENGINEERING")
st.title("Enterprise Cloud SRE & Incident Runbook Assistant")
if not PDF.is_file():
    st.warning(f"Place your authorized PDF at {PDF} and reload.")
    st.stop()
with st.spinner("Checking the local runbook index…"):
    idx = index()
for column, name, value in zip(st.columns(4), ["PDF pages", "Chunks", "ChromaDB", "Encoder"],
                               [idx.pages, idx.db.count(), "Ready", MODEL]):
    column.metric(name, value)
questions = json.loads((ROOT / "questions.json").read_text())
st.divider()
for n, (col, prompt) in enumerate(zip(st.columns(5), questions), 1):
    if col.button(f"Q{n}", help=prompt, use_container_width=True):
        st.session_state["query"] = prompt

with st.form("search"):
    query = st.text_area("Ask about the runbook", key="query", height=90)
    ask = st.form_submit_button("Ask Question", type="primary")
batch = st.button("Run All Assessment Questions")
for q in questions if batch else ([query] if ask else []):
    result, context = respond(q)
    with st.container(border=True):
        st.markdown(f"**{q}**")
        st.write(result["answer"])
        if context:
            with st.expander(f"Source · PDF page {result['sources'][0]}"):
                st.text(context)
