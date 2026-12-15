import json
from pathlib import Path

import pandas as pd
import streamlit as st

RESULTS = Path(__file__).resolve().parent / "results"
COLUMNS = [
    "faithfulness",
    "answer_relevancy",
    "context_precision",
    "context_recall",
    "answer_correctness",
    "refused_when_unanswerable",
    "wrongly_refused",
    "source_hit",
    "n_questions",
]

st.set_page_config(page_title="Enterprise RAG Dashboard", layout="wide")
st.title("Enterprise RAG Assistant: evaluation dashboard")

runs = sorted(p.parent.name for p in RESULTS.glob("*/summary.json"))
if not runs:
    st.warning("No results yet. Run: python3 eval/run_eval.py baseline dev")
    st.stop()

summaries = {run: json.loads((RESULTS / run / "summary.json").read_text()) for run in runs}
table = pd.DataFrame(summaries).T.reindex(columns=COLUMNS)

st.subheader("Runs compared")
st.caption("Each row is one run (config name and split). n_questions shows how many questions it covers.")
st.dataframe(table.apply(pd.to_numeric, errors="coerce").round(3), use_container_width=True)

st.subheader("Compare one metric across runs")
metric = st.selectbox("Metric", COLUMNS[:-1])
st.bar_chart(pd.to_numeric(table[metric], errors="coerce"))

st.subheader("Browse answers")
run = st.selectbox("Run", runs)
answers = [json.loads(line) for line in (RESULTS / run / "answers.jsonl").read_text().splitlines()]
df = pd.DataFrame(answers)

categories = sorted(df["category"].unique())
chosen = st.multiselect("Category", categories, default=categories)
only_refused = st.checkbox("Only refused answers")

view = df[df["category"].isin(chosen)]
if only_refused:
    view = view[view["refused"]]

st.write(f"Showing {len(view)} of {len(df)} questions")
for _, r in view.iterrows():
    status = "REFUSED" if r["refused"] else "ANSWERED"
    with st.expander(f"[{status}] {r['id']}: {r['question']}"):
        st.write("**Answer:**", r["response"])
        st.write("**Reference answer:**", r["reference"])
        st.write("**Cited files:**", ", ".join(r["cited_files"]) or "none")
        st.write("**Expected files:**", ", ".join(r["expected_files"]) or "none")