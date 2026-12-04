"""Streamlit dashboard for department leaders.

Run from the project root:  streamlit run app/dashboard.py

Reads the processed CSVs written by `python run_weekly.py`. If they do
not exist yet, the dashboard says so and tells the user to run the
pipeline first. All data is mock / fictional.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED = PROJECT_ROOT / "data" / "processed"

st.set_page_config(page_title="Utilization — Department leaders", layout="wide")
st.title("Weekly utilization — department leaders")
st.caption(
    "ALL DATA IS MOCK / FICTIONAL, generated for this model. "
    "Not real Darkroom data, not real client data."
)

weekly_path = PROCESSED / "weekly_utilization.csv"
if not weekly_path.exists():
    st.warning("No processed data yet. Run `python run_weekly.py` first, then refresh this page.")
    st.stop()

weekly = pd.read_csv(weekly_path)
dept_summary = pd.read_csv(PROCESSED / "department_summary.csv")
hiring = pd.read_csv(PROCESSED / "hiring_case.csv")
capacity = pd.read_csv(PROCESSED / "capacity_by_md.csv")

departments = ["All"] + sorted(weekly["department"].unique().tolist())
dept = st.selectbox("Department", departments)
view = weekly if dept == "All" else weekly[weekly["department"] == dept]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Billable utilization", f"{view['billable_hours'].sum() / view['capacity_hours'].sum() * 100:.1f}%")
col2.metric("Billed revenue", f"${view['billed_revenue_usd'].sum():,.0f}")
col3.metric("Effective utilization", f"{view['billable_hours'].sum() / view['effective_capacity_hours'].sum() * 100:.1f}%")
col4.metric("Weeks in view", str(view["week_start"].nunique()))

st.subheader("Billable utilization by week")
pivot = view.pivot(index="week_start", columns="department", values="billable_utilization")
st.line_chart(pivot)
st.caption("Target: 80%. Hire trigger (effective): 85%. Over-utilization: 90%.")

st.subheader("Department summary — whole period")
st.dataframe(dept_summary, use_container_width=True)

st.subheader("Hiring case")
st.dataframe(hiring, use_container_width=True)

st.subheader("Capacity by Managing Director")
md_view = capacity if dept == "All" else capacity[capacity["department"] == dept]
st.dataframe(md_view, use_container_width=True)

st.subheader("Weekly detail")
st.dataframe(view.sort_values(["week_start", "department"]), use_container_width=True)
