"""Hiring case: decision rule and margin impact.

Decision rule (from config/assumptions.yaml):
    Hire if a department's effective utilization is above the hire
    trigger (0.85) in 3 or more of the last 4 weeks.

Margin impact for one hire, per month:
    new billable hours  = 40 hrs/week x target utilization (0.80)
                          x 4.333 weeks/month, after the 4-week ramp
    new revenue         = new billable hours x new hire billable rate
    new cost            = annual cost / 12 x (1 + overhead %)
    monthly margin      = new revenue - new cost

The numbers are deliberately simple and shown in full in the report,
so a Finance lead can check every line. The ramp is handled by
reporting the steady-state month (after ramp) and saying so.
"""

import pandas as pd


def hiring_decision(
    capacity: pd.DataFrame,
    hire_trigger: float = 0.85,
    target_utilization: float = 0.80,
    annual_cost_usd: float = 79040,
    new_hire_billable_rate: float = 150,
    overhead_pct: float = 0.10,
    weeks_per_month: float = 4.333,
    ramp_weeks: int = 4,
) -> pd.DataFrame:
    rows = []
    last_4_weeks = sorted(capacity["week_start"].unique())[-4:]
    recent = capacity[capacity["week_start"].isin(last_4_weeks)]
    for dept, group in recent.groupby("department"):
        weeks_over = int((group["effective_utilization"] > hire_trigger).sum())
        avg_effective = round(float(group["effective_utilization"].mean()), 4)
        recommend = weeks_over >= 3
        monthly_hours = 40 * target_utilization * weeks_per_month
        monthly_revenue = round(monthly_hours * new_hire_billable_rate, 2)
        monthly_cost = round(annual_cost_usd / 12 * (1 + overhead_pct), 2)
        rows.append(
            {
                "department": dept,
                "managing_director": group["managing_director"].iloc[0],
                "weeks_over_trigger_last_4": weeks_over,
                "avg_effective_utilization_last_4": avg_effective,
                "hire_trigger": hire_trigger,
                "recommendation": "HIRE" if recommend else "No hire",
                "role": "Media Analyst" if dept == "Media" else f"{dept} Analyst",
                "new_hire_monthly_billable_hours": round(monthly_hours, 1),
                "new_hire_monthly_revenue_usd": monthly_revenue if recommend else 0.0,
                "new_hire_monthly_cost_usd": monthly_cost if recommend else 0.0,
                "monthly_margin_usd": round(monthly_revenue - monthly_cost, 2) if recommend else 0.0,
                "ramp_weeks": ramp_weeks,
                "note": (
                    "Steady-state month, after ramp. One hire only."
                    if recommend
                    else "Below the hire trigger in the last 4 weeks."
                ),
            }
        )
    return pd.DataFrame(rows).sort_values(
        "avg_effective_utilization_last_4", ascending=False
    ).reset_index(drop=True)
