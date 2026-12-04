"""Reconciliation tests on the real generated data.

These are the tests that matter for trust: the weekly table, the
department summary and the Excel pack must all tie back to the raw
time log. If any of these fail, a number in the report is wrong.
"""

from pathlib import Path

import pandas as pd

from src.load import load_all
from src.pipeline_forecast import forecast_by_week
from src.shadow_fte import effective_utilization
from src.utilization import department_summary, weekly_utilization

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_weekly_billed_revenue_ties_to_time_log():
    frames = load_all()
    weekly = weekly_utilization(frames)
    raw_total = float(frames["time_log"]["billed_amount_usd"].sum())
    weekly_total = float(weekly["billed_revenue_usd"].sum())
    assert abs(raw_total - weekly_total) < 0.01


def test_department_summary_ties_to_weekly_table():
    frames = load_all()
    weekly = weekly_utilization(frames)
    dept = department_summary(weekly)
    assert abs(float(dept["billed_revenue_usd"].sum())
               - float(weekly["billed_revenue_usd"].sum())) < 0.01
    assert abs(float(dept["billable_hours"].sum())
               - float(weekly["billable_hours"].sum())) < 0.01


def test_billable_hours_never_exceed_capacity_in_a_week():
    frames = load_all()
    weekly = weekly_utilization(frames)
    assert (weekly["billable_hours"] <= weekly["capacity_hours"]).all()


def test_effective_utilization_is_below_billable_utilization():
    # Shadow adds capacity, so effective utilization must be lower.
    frames = load_all()
    weekly = effective_utilization(weekly_utilization(frames), frames["shadow_tasks"])
    assert (weekly["effective_utilization"] <= weekly["billable_utilization"]).all()


def test_pipeline_weighted_hours_tie_to_forecast():
    frames = load_all()
    forecast = forecast_by_week(frames["pipeline"])
    assert abs(float(forecast["weighted_hours"].sum())
               - float(frames["pipeline"]["weighted_hours"].sum())) < 0.01
    assert abs(float(forecast["weighted_amount_usd"].sum())
               - float(frames["pipeline"]["weighted_amount_usd"].sum())) < 0.01


def test_processed_outputs_exist_and_tie():
    processed = PROJECT_ROOT / "data" / "processed" / "weekly_utilization.csv"
    assert processed.exists(), "run `python run_weekly.py` before pytest"
    saved = pd.read_csv(processed)
    frames = load_all()
    weekly = weekly_utilization(frames)
    assert abs(float(saved["billed_revenue_usd"].sum())
               - float(weekly["billed_revenue_usd"].sum())) < 0.01
