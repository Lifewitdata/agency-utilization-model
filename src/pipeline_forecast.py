"""Turn pipeline deals into forecast hours, by department and week.

A deal's probability comes from its stage (config/assumptions.yaml):
    weighted_amount_usd = amount_usd x probability
    weighted_hours      = hours_required x probability

Forecast hours for a week are the weighted hours of deals expected to
close that week. Won deals count in full, Lost deals count as zero.
This is the demand side of the capacity question: how many hours will
the pipeline need, and when?
"""

import pandas as pd

STAGE_WEIGHTS = {
    "Prospecting": 0.10,
    "Discovery": 0.25,
    "Proposal": 0.50,
    "Negotiation": 0.75,
    "Won": 1.00,
    "Lost": 0.00,
}


def apply_stage_weights(pipeline: pd.DataFrame) -> pd.DataFrame:
    frame = pipeline.copy()
    frame["probability"] = frame["stage"].map(STAGE_WEIGHTS)
    frame["weighted_amount_usd"] = (frame["amount_usd"] * frame["probability"]).round(2)
    frame["weighted_hours"] = (frame["hours_required"] * frame["probability"]).round(1)
    return frame


def forecast_by_week(pipeline: pd.DataFrame) -> pd.DataFrame:
    frame = apply_stage_weights(pipeline)
    forecast = (
        frame.groupby(["expected_close_week", "department"])
        .agg(
            deals=("deal_id", "count"),
            pipeline_amount_usd=("amount_usd", "sum"),
            weighted_amount_usd=("weighted_amount_usd", "sum"),
            hours_required=("hours_required", "sum"),
            weighted_hours=("weighted_hours", "sum"),
        )
        .reset_index()
        .sort_values(["expected_close_week", "department"])
        .reset_index(drop=True)
    )
    return forecast


def pipeline_summary(pipeline: pd.DataFrame) -> dict:
    frame = apply_stage_weights(pipeline)
    open_deals = frame[~frame["stage"].isin(["Won", "Lost"])]
    return {
        "total_deals": int(len(frame)),
        "open_deals": int(len(open_deals)),
        "won_deals": int((frame["stage"] == "Won").sum()),
        "lost_deals": int((frame["stage"] == "Lost").sum()),
        "total_amount_usd": int(frame["amount_usd"].sum()),
        "weighted_amount_usd": int(frame["weighted_amount_usd"].sum()),
        "total_hours_required": int(frame["hours_required"].sum()),
        "weighted_hours": float(frame["weighted_hours"].sum()),
    }
