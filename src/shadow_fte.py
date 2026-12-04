"""Shadow AI capacity layer.

Shadow is the agency's AI platform. A Shadow task saves staff hours
every week. Those saved hours count as extra capacity:

    effective_capacity_hours = capacity_hours + shadow_hours_saved
    effective_utilization    = billable_hours / effective_capacity_hours
    shadow_fte               = shadow_hours_saved / 40

If effective utilization is still above the hire trigger (85%) after
counting Shadow, the department genuinely needs a person — the AI
capacity is not enough on its own. That is the Media story in this
mock data: Shadow helps, but Media stays over the trigger.
"""

import pandas as pd


def shadow_by_department(shadow_tasks: pd.DataFrame) -> pd.DataFrame:
    live = shadow_tasks[shadow_tasks["status"] == "Live"]
    summary = (
        live.groupby("department")
        .agg(
            live_tasks=("task_id", "count"),
            hours_saved_per_week=("hours_saved_per_week", "sum"),
            staff_affected=("staff_affected", "sum"),
        )
        .reset_index()
    )
    summary["shadow_fte"] = (summary["hours_saved_per_week"] / 40).round(2)
    return summary


def effective_utilization(weekly: pd.DataFrame, shadow_tasks: pd.DataFrame) -> pd.DataFrame:
    saved = shadow_by_department(shadow_tasks).set_index("department")["hours_saved_per_week"]
    frame = weekly.copy()
    frame["shadow_hours_saved"] = frame["department"].map(saved).fillna(0)
    frame["effective_capacity_hours"] = frame["capacity_hours"] + frame["shadow_hours_saved"]
    frame["effective_utilization"] = (
        frame["billable_hours"] / frame["effective_capacity_hours"]
    ).round(4)
    frame["shadow_fte"] = (frame["shadow_hours_saved"] / 40).round(2)
    return frame


def shadow_summary(shadow_tasks: pd.DataFrame) -> dict:
    live = shadow_tasks[shadow_tasks["status"] == "Live"]
    return {
        "total_tasks": int(len(shadow_tasks)),
        "live_tasks": int(len(live)),
        "pilot_tasks": int((shadow_tasks["status"] == "Pilot").sum()),
        "hours_saved_per_week": int(live["hours_saved_per_week"].sum()),
        "shadow_fte": round(float(live["hours_saved_per_week"].sum()) / 40, 2),
    }
