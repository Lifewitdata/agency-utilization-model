"""Per-Managing-Director capacity tracker.

One row per MD per week: the MD's department, headcount, capacity,
billable hours actually logged, forecast hours from the pipeline, and
what is left. Status is decided from effective utilization (after
Shadow, from src/shadow_fte.py):
    Over capacity  : effective utilization > 0.85 (hire trigger)
    At risk        : effective utilization > 0.80 (target)
    OK             : at or below target
"""

import pandas as pd


def capacity_by_md(
    weekly_effective: pd.DataFrame, forecast: pd.DataFrame, roster: pd.DataFrame
) -> pd.DataFrame:
    md_of = roster.drop_duplicates("department").set_index("department")["managing_director"]
    frame = weekly_effective.copy()
    frame["managing_director"] = frame["department"].map(md_of)

    forecast_hours = (
        forecast.groupby(["expected_close_week", "department"])["weighted_hours"]
        .sum()
        .rename("forecast_hours_next_deals")
    )
    frame = frame.merge(
        forecast_hours,
        left_on=["week_start", "department"],
        right_index=True,
        how="left",
    )
    frame["forecast_hours_next_deals"] = frame["forecast_hours_next_deals"].fillna(0)
    frame["available_hours"] = frame["effective_capacity_hours"] - frame["billable_hours"]
    frame["forecast_gap_hours"] = (
        frame["forecast_hours_next_deals"] - frame["available_hours"]
    ).round(1)

    def status(util: float) -> str:
        if util > 0.85:
            return "Over capacity"
        if util > 0.80:
            return "At risk"
        return "OK"

    frame["status"] = frame["effective_utilization"].map(status)
    cols = [
        "week_start", "managing_director", "department", "staff_count",
        "capacity_hours", "shadow_hours_saved", "effective_capacity_hours",
        "billable_hours", "available_hours", "billable_utilization",
        "effective_utilization", "forecast_hours_next_deals",
        "forecast_gap_hours", "status",
    ]
    return frame[cols].sort_values(["week_start", "department"]).reset_index(drop=True)


def md_summary(capacity: pd.DataFrame) -> pd.DataFrame:
    summary = (
        capacity.groupby(["managing_director", "department"])
        .agg(
            weeks=("week_start", "nunique"),
            staff_count=("staff_count", "max"),
            avg_effective_utilization=("effective_utilization", "mean"),
            weeks_over_capacity=("status", lambda s: int((s == "Over capacity").sum())),
            weeks_at_risk=("status", lambda s: int((s == "At risk").sum())),
            total_forecast_gap_hours=("forecast_gap_hours", "sum"),
        )
        .reset_index()
    )
    summary["avg_effective_utilization"] = summary["avg_effective_utilization"].round(4)
    summary["total_forecast_gap_hours"] = summary["total_forecast_gap_hours"].round(1)
    return summary.sort_values("avg_effective_utilization", ascending=False).reset_index(drop=True)
