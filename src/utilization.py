"""Weekly utilization, billed revenue, MRR utilization and NRR.

Definitions (also in README.md):
- capacity_hours      = staff x weekly_capacity_hours (40) for the week
- billable_utilization = billable_hours / capacity_hours
- billed_revenue_usd   = sum of time_log.billed_amount_usd for the week.
  This is the one source of truth for revenue. The reconciliation test
  checks the weekly table ties back to this exact sum.
- realization          = billed_revenue / (billable_hours x standard rate).
  Below 100% means some hours were written off or discounted.
- mrr_utilization      = monthly billed revenue / total contracted MRR.
  Monthly billed revenue = weekly billed revenue x weeks_per_month (4.333).
  Above 100% means project / overage billing on top of the retainer.
- nrr_pct (per client) = (start MRR + expansion - contraction - churn)
                         / start MRR x 100, taken from clients.csv.
"""

import pandas as pd


def weekly_utilization(frames: dict, weeks_per_month: float = 4.333) -> pd.DataFrame:
    roster = frames["roster"]
    log = frames["time_log"].copy()
    clients = frames["clients"]

    rate = roster.set_index("employee_id")["billable_rate_usd_per_hr"]
    log["standard_amount_usd"] = log["billable_hours"] * log["employee_id"].map(rate)

    # MRR is per department: each department's clients carry its MRR.
    # mrr_utilization = monthly billed revenue / that department's MRR.
    # Above 100% means project / overage billing on top of the retainer.
    dept_mrr = (
        clients.groupby("department")["monthly_mrr_usd"].sum().rename("mrr_usd")
    )

    grouped = (
        log.groupby(["week_start", "department"])
        .agg(
            staff_count=("employee_id", "nunique"),
            billable_hours=("billable_hours", "sum"),
            non_billable_hours=("non_billable_hours", "sum"),
            internal_hours=("internal_hours", "sum"),
            total_hours=("total_hours", "sum"),
            billed_revenue_usd=("billed_amount_usd", "sum"),
            standard_amount_usd=("standard_amount_usd", "sum"),
        )
        .reset_index()
    )
    grouped["capacity_hours"] = grouped["staff_count"] * 40
    grouped["billable_utilization"] = (grouped["billable_hours"] / grouped["capacity_hours"]).round(4)
    grouped["realization"] = (grouped["billed_revenue_usd"] / grouped["standard_amount_usd"]).round(4)
    grouped["monthly_billed_revenue_usd"] = (grouped["billed_revenue_usd"] * weeks_per_month).round(2)
    grouped = grouped.merge(dept_mrr, on="department", how="left")
    grouped["mrr_utilization"] = (grouped["monthly_billed_revenue_usd"] / grouped["mrr_usd"]).round(4)
    grouped["billed_revenue_usd"] = grouped["billed_revenue_usd"].round(2)
    return grouped.sort_values(["week_start", "department"]).reset_index(drop=True)


def department_summary(weekly: pd.DataFrame) -> pd.DataFrame:
    """One row per department across the whole period."""
    summary = (
        weekly.groupby("department")
        .agg(
            weeks=("week_start", "nunique"),
            staff_count=("staff_count", "max"),
            capacity_hours=("capacity_hours", "sum"),
            billable_hours=("billable_hours", "sum"),
            billed_revenue_usd=("billed_revenue_usd", "sum"),
            standard_amount_usd=("standard_amount_usd", "sum"),
        )
        .reset_index()
    )
    summary["billable_utilization"] = (summary["billable_hours"] / summary["capacity_hours"]).round(4)
    summary["realization"] = (summary["billed_revenue_usd"] / summary["standard_amount_usd"]).round(4)
    summary["weeks_over_90pct"] = [
        int(((weekly[weekly["department"] == d]["billable_utilization"]) > 0.90).sum())
        for d in summary["department"]
    ]
    return summary.sort_values("billable_utilization", ascending=False).reset_index(drop=True)


def client_nrr(clients: pd.DataFrame) -> pd.DataFrame:
    """Client NRR, recomputed from the components (not trusted blindly)."""
    frame = clients.copy()
    frame["nrr_recomputed_pct"] = (
        (frame["mrr_start_usd"] + frame["expansion_usd"]
         - frame["contraction_usd"] - frame["churn_usd"])
        / frame["mrr_start_usd"] * 100
    ).round(1)
    frame["nrr_matches"] = (frame["nrr_recomputed_pct"] - frame["nrr_pct"]).abs() < 0.11
    return frame.sort_values("nrr_recomputed_pct").reset_index(drop=True)


def agency_nrr(clients: pd.DataFrame) -> float:
    start = float(clients["mrr_start_usd"].sum())
    current = float(clients["monthly_mrr_usd"].sum())
    return round(current / start * 100, 1)
