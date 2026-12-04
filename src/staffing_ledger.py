"""Staffing ledger: the custom deal ledger and open-role placeholders.

Two outputs:
1. deal_ledger — every pipeline deal with its weighted hours, the
   department that would deliver it, and whether the department has
   spare capacity to deliver it. A deal's hours are delivered over the
   4 weeks from its close week, so the check compares weighted hours
   with spare hours across that 4-week window — not with one week.
   For weeks inside the 8-week time-log window, spare hours are the
   actual available hours from the capacity table. For later weeks,
   spare hours are forecast from the department's recent average
   billable utilization (last 4 weeks) plus Shadow hours saved.
   A deal is flagged "At risk" when its weighted hours are bigger
   than the window's spare hours.
2. open_roles — placeholder rows for roles the model recommends or
   holds for later. These are NOT filled jobs and NOT real vacancies;
   they are planning placeholders, labelled as such.
"""

import pandas as pd

from .pipeline_forecast import apply_stage_weights
from .shadow_fte import shadow_by_department

DELIVERY_WINDOW_WEEKS = 4


def build_deal_ledger(
    pipeline: pd.DataFrame,
    capacity: pd.DataFrame,
    roster: pd.DataFrame | None = None,
    shadow_tasks: pd.DataFrame | None = None,
) -> pd.DataFrame:
    deals = apply_stage_weights(pipeline)
    capacity = capacity.copy()
    capacity["week_start"] = pd.to_datetime(capacity["week_start"])
    deals["expected_close_week"] = pd.to_datetime(deals["expected_close_week"])

    actual_spare = capacity.set_index(["week_start", "department"])["available_hours"].to_dict()

    # Forecast spare hours per week, per department, for weeks after the
    # time-log window: capacity x (1 - recent billable utilization)
    # + Shadow hours saved. Recent = average of the last 4 weeks.
    forecast_spare: dict[str, float] = {}
    if roster is not None:
        staff = roster.groupby("department").size()
        saved = {}
        if shadow_tasks is not None:
            saved = shadow_by_department(shadow_tasks).set_index("department")[
                "hours_saved_per_week"
            ].to_dict()
        last_4 = sorted(capacity["week_start"].unique())[-4:]
        recent = capacity[capacity["week_start"].isin(last_4)]
        avg_util = recent.groupby("department")["billable_utilization"].mean().to_dict()
        for dept, count in staff.items():
            forecast_spare[dept] = round(
                int(count) * 40 * (1 - avg_util.get(dept, 0.80)) + saved.get(dept, 0), 1
            )

    def spare_for(week: pd.Timestamp, dept: str) -> tuple[float, str]:
        if (week, dept) in actual_spare:
            return float(actual_spare[(week, dept)]), "actual week"
        return forecast_spare.get(dept, 0.0), "forecast from recent utilization"

    rows = []
    for _, deal in deals.iterrows():
        window_weeks = pd.date_range(deal["expected_close_week"], periods=DELIVERY_WINDOW_WEEKS, freq="W-MON")
        window_spare = 0.0
        bases = set()
        for week in window_weeks:
            spare, basis = spare_for(week, deal["department"])
            window_spare += spare
            bases.add(basis)
        window_spare = round(window_spare, 1)
        rows.append(
            {
                "deal_id": deal["deal_id"],
                "deal_name": deal["deal_name"],
                "department": deal["department"],
                "stage": deal["stage"],
                "amount_usd": deal["amount_usd"],
                "weighted_amount_usd": deal["weighted_amount_usd"],
                "hours_required": deal["hours_required"],
                "weighted_hours": deal["weighted_hours"],
                "expected_close_week": deal["expected_close_week"].strftime("%Y-%m-%d"),
                "delivery_window_weeks": DELIVERY_WINDOW_WEEKS,
                "window_spare_hours": window_spare,
                "window_spare_basis": "; ".join(sorted(bases)),
                "delivery_flag": "At risk" if deal["weighted_hours"] > window_spare else "Covered",
            }
        )
    return pd.DataFrame(rows)


def open_roles(hiring: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, row in hiring.iterrows():
        if row["recommendation"] == "HIRE":
            rows.append(
                {
                    "role_id": f"ROLE-{row['department'][:3].upper()}-01",
                    "role": row["role"],
                    "department": row["department"],
                    "managing_director": row["managing_director"],
                    "status": "Open — recommended by the model",
                    "monthly_margin_usd": row["monthly_margin_usd"],
                    "note": "Planning placeholder, not a real vacancy.",
                }
            )
    # One held placeholder: the next most-loaded department, kept for
    # the following quarter rather than hired now.
    rows.append(
        {
            "role_id": "ROLE-DAT-01",
            "role": "Data Analyst",
            "department": "Data",
            "managing_director": "James Okafor",
            "status": "Placeholder — next quarter, not open now",
            "monthly_margin_usd": 0.0,
            "note": "Planning placeholder, not a real vacancy.",
        }
    )
    return pd.DataFrame(rows)
