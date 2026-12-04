"""Unit tests for src/pipeline_forecast.py."""

import pandas as pd

from src.pipeline_forecast import STAGE_WEIGHTS, apply_stage_weights, forecast_by_week, pipeline_summary


def _pipeline():
    return pd.DataFrame(
        [
            {"deal_id": "D001", "deal_name": "A", "department": "Media", "stage": "Negotiation",
             "amount_usd": 100000, "hours_required": 200, "expected_close_week": "2026-11-02"},
            {"deal_id": "D002", "deal_name": "B", "department": "Media", "stage": "Proposal",
             "amount_usd": 40000, "hours_required": 100, "expected_close_week": "2026-11-02"},
            {"deal_id": "D003", "deal_name": "C", "department": "Data", "stage": "Lost",
             "amount_usd": 50000, "hours_required": 80, "expected_close_week": "2026-11-09"},
            {"deal_id": "D004", "deal_name": "D", "department": "Data", "stage": "Won",
             "amount_usd": 30000, "hours_required": 60, "expected_close_week": "2026-11-09"},
        ]
    )


def test_stage_weights_match_assumptions():
    assert STAGE_WEIGHTS == {
        "Prospecting": 0.10, "Discovery": 0.25, "Proposal": 0.50,
        "Negotiation": 0.75, "Won": 1.00, "Lost": 0.00,
    }


def test_weighted_amount_and_hours():
    frame = apply_stage_weights(_pipeline())
    # Negotiation 0.75: 100,000 -> 75,000 and 200 hrs -> 150 hrs.
    assert frame.loc[frame["deal_id"] == "D001", "weighted_amount_usd"].iloc[0] == 75000.0
    assert frame.loc[frame["deal_id"] == "D001", "weighted_hours"].iloc[0] == 150.0
    # Lost counts as zero, Won counts in full.
    assert frame.loc[frame["deal_id"] == "D003", "weighted_amount_usd"].iloc[0] == 0.0
    assert frame.loc[frame["deal_id"] == "D004", "weighted_amount_usd"].iloc[0] == 30000.0


def test_forecast_groups_by_week_and_department():
    forecast = forecast_by_week(_pipeline())
    media = forecast[(forecast["expected_close_week"] == "2026-11-02")
                     & (forecast["department"] == "Media")]
    assert media.iloc[0]["weighted_hours"] == 200.0  # 150 + 50
    assert media.iloc[0]["weighted_amount_usd"] == 95000.0  # 75,000 + 20,000


def test_pipeline_summary_counts():
    summary = pipeline_summary(_pipeline())
    assert summary["total_deals"] == 4
    assert summary["open_deals"] == 2
    assert summary["won_deals"] == 1
    assert summary["lost_deals"] == 1
    assert summary["weighted_amount_usd"] == 125000
