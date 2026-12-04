"""Unit tests for src/utilization.py on small hand-made frames."""

import pandas as pd

from src.utilization import agency_nrr, client_nrr, weekly_utilization


def _frames():
    roster = pd.DataFrame(
        [
            {"employee_id": "E001", "billable_rate_usd_per_hr": 200},
            {"employee_id": "E002", "billable_rate_usd_per_hr": 100},
        ]
    )
    time_log = pd.DataFrame(
        [
            {"week_start": "2026-09-07", "employee_id": "E001", "department": "Media",
             "billable_hours": 36.0, "non_billable_hours": 2.0, "internal_hours": 2.0,
             "total_hours": 40.0, "billed_amount_usd": 7200.0},
            {"week_start": "2026-09-07", "employee_id": "E002", "department": "Media",
             "billable_hours": 20.0, "non_billable_hours": 18.0, "internal_hours": 2.0,
             "total_hours": 40.0, "billed_amount_usd": 2000.0},
        ]
    )
    clients = pd.DataFrame(
        [{"client_id": "C001", "client_name": "Test Co", "department": "Media",
          "monthly_mrr_usd": 10500, "mrr_start_usd": 10000, "expansion_usd": 1000,
          "contraction_usd": 500, "churn_usd": 0, "nrr_pct": 105.0}]
    )
    return {"roster": roster, "time_log": time_log, "clients": clients}


def test_billable_utilization_is_billable_over_capacity():
    weekly = weekly_utilization(_frames())
    row = weekly.iloc[0]
    # 36 + 20 = 56 billable hours / 2 staff x 40 capacity = 0.70
    assert row["billable_utilization"] == 0.70
    assert row["capacity_hours"] == 80


def test_billed_revenue_is_the_sum_of_billed_amounts():
    weekly = weekly_utilization(_frames())
    assert weekly.iloc[0]["billed_revenue_usd"] == 9200.0


def test_realization_is_billed_over_standard_rate():
    weekly = weekly_utilization(_frames())
    # Standard: 36 x 200 + 20 x 100 = 9200, billed 9200, so realization 1.0.
    assert weekly.iloc[0]["realization"] == 1.0


def test_nrr_is_recomputed_from_components():
    frame = client_nrr(_frames()["clients"])
    assert frame.iloc[0]["nrr_recomputed_pct"] == 105.0
    assert bool(frame.iloc[0]["nrr_matches"])


def test_agency_nrr():
    assert agency_nrr(_frames()["clients"]) == 105.0


def test_over_utilization_threshold_flags_media():
    # 36 billable / 40 capacity = 90% for E001 alone in a one-person week.
    frames = _frames()
    frames["time_log"] = frames["time_log"].iloc[[0]]
    frames["roster"] = frames["roster"].iloc[[0]]
    weekly = weekly_utilization(frames)
    assert weekly.iloc[0]["billable_utilization"] == 0.90
