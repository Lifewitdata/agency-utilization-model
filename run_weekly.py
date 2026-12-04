"""One command: data -> calc -> report -> AI summary.

    python run_weekly.py

Steps:
  1. Generate the mock data (seed 42, same files every run), unless
     --no-regenerate is passed.
  2. Load and validate the CSVs.
  3. Weekly utilization, MRR utilization, NRR, Shadow effective
     utilization, pipeline forecast, per-MD capacity, hiring case,
     deal ledger and open roles.
  4. Export the processed CSVs and the Excel pack.
  5. Build the DuckDB warehouse (warehouse.duckdb) from the SQL files.
  6. Write the weekly AI summary (live Claude if ANTHROPIC_API_KEY is
     set in .env, otherwise the offline fallback — which says so).

All data is mock / fictional. See README.md.
"""

import argparse
import os
import sys
from pathlib import Path

import duckdb
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from src import generate_data  # noqa: E402
from src.ai_summary import weekly_summary  # noqa: E402
from src.capacity import capacity_by_md, md_summary  # noqa: E402
from src.export import export_all  # noqa: E402
from src.hiring_case import hiring_decision  # noqa: E402
from src.load import load_all  # noqa: E402
from src.pipeline_forecast import forecast_by_week, pipeline_summary  # noqa: E402
from src.shadow_fte import effective_utilization, shadow_summary  # noqa: E402
from src.staffing_ledger import build_deal_ledger, open_roles  # noqa: E402
from src.utilization import agency_nrr, client_nrr, department_summary, weekly_utilization  # noqa: E402


def load_assumptions() -> dict:
    with open(PROJECT_ROOT / "config" / "assumptions.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_dotenv() -> None:
    """Read .env into os.environ if present. Never overwrites real env vars."""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def build_warehouse() -> Path:
    """Run the SQL files against the CSVs and build warehouse.duckdb."""
    db_path = PROJECT_ROOT / "warehouse.duckdb"
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    try:
        for name in ["01_staging.sql", "02_utilization_weekly.sql", "03_pipeline_hours.sql"]:
            sql = (PROJECT_ROOT / "sql" / name).read_text(encoding="utf-8")
            con.execute(sql)
    finally:
        con.close()
    return db_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the weekly utilization pipeline.")
    parser.add_argument("--no-regenerate", action="store_true",
                        help="Do not regenerate the mock data; use the CSVs already in data/raw/.")
    args = parser.parse_args()

    load_dotenv()
    assumptions = load_assumptions()
    cap = assumptions["capacity"]
    hiring_cfg = assumptions["hiring"]

    if not args.no_regenerate:
        print("Step 1 — generating mock data (seed 42, fictional)...")
        generate_data.main()
    else:
        print("Step 1 — using existing data/raw/ (no regenerate).")

    print("Step 2 — loading and validating...")
    frames = load_all()

    print("Step 3 — calculating utilization, Shadow, pipeline, capacity...")
    weekly = weekly_utilization(frames, assumptions["period"]["weeks_per_month"])
    weekly = effective_utilization(weekly, frames["shadow_tasks"])
    dept = department_summary(weekly)
    clients = client_nrr(frames["clients"])
    forecast = forecast_by_week(frames["pipeline"])
    capacity = capacity_by_md(weekly, forecast, frames["roster"])
    md = md_summary(capacity)
    hiring = hiring_decision(
        capacity,
        hire_trigger=cap["hire_trigger_utilization"],
        target_utilization=cap["target_utilization"],
        annual_cost_usd=hiring_cfg["annual_cost_usd"],
        new_hire_billable_rate=hiring_cfg["new_hire_billable_rate_usd_per_hr"],
        overhead_pct=hiring_cfg["overhead_pct"],
        weeks_per_month=assumptions["period"]["weeks_per_month"],
        ramp_weeks=hiring_cfg["ramp_weeks"],
    )
    ledger = build_deal_ledger(
        frames["pipeline"], capacity, frames["roster"], frames["shadow_tasks"]
    )
    roles = open_roles(hiring)

    total_billed = float(weekly["billed_revenue_usd"].sum())
    total_billable = float(weekly["billable_hours"].sum())
    total_capacity = float(weekly["capacity_hours"].sum())

    summary_lines = [
        "Darkroom utilization model — weekly run (ALL DATA IS MOCK / FICTIONAL)",
        f"Period: {weekly['week_start'].min()} to {weekly['week_start'].max()} "
        f"({weekly['week_start'].nunique()} weeks, {len(frames['roster'])} staff, "
        f"{len(frames['clients'])} clients, {len(frames['pipeline'])} pipeline deals)",
        f"Total billable hours: {total_billable:,.1f} / {total_capacity:,.0f} capacity hours "
        f"({total_billable / total_capacity * 100:.1f}% agency billable utilization)",
        f"Total billed revenue: ${total_billed:,.2f}",
        f"Agency NRR: {agency_nrr(frames['clients'])}%",
        f"Shadow AI: {shadow_summary(frames['shadow_tasks'])['hours_saved_per_week']} hours saved "
        f"per week ({shadow_summary(frames['shadow_tasks'])['shadow_fte']} FTE)",
        f"Pipeline: {pipeline_summary(frames['pipeline'])['open_deals']} open deals, "
        f"${pipeline_summary(frames['pipeline'])['weighted_amount_usd']:,} weighted, "
        f"{pipeline_summary(frames['pipeline'])['weighted_hours']:,.1f} weighted hours",
        "Department billable utilization:",
    ]
    for _, row in dept.iterrows():
        summary_lines.append(
            f"  - {row['department']}: {row['billable_utilization'] * 100:.1f}% "
            f"({row['billable_hours']:,.1f} hrs, ${row['billed_revenue_usd']:,.0f} billed, "
            f"above 90% in {int(row['weeks_over_90pct'])} of {int(row['weeks'])} weeks)"
        )
    for _, row in hiring.iterrows():
        summary_lines.append(
            f"Hiring: {row['department']} — {row['recommendation']} "
            f"(effective utilization {row['avg_effective_utilization_last_4'] * 100:.1f}% "
            f"in the last 4 weeks, {int(row['weeks_over_trigger_last_4'])} weeks over trigger; "
            f"monthly margin ${row['monthly_margin_usd']:,.0f})"
        )

    print("Step 4 — exporting processed CSVs and the Excel pack...")
    tables = {
        "weekly_utilization": weekly,
        "department_summary": dept,
        "capacity_by_md": capacity,
        "pipeline_forecast": forecast,
        "hiring_case": hiring,
        "deal_ledger": ledger,
        "open_roles": roles,
        "summary_text": "\n".join(summary_lines),
    }
    written = export_all(tables)
    for key, path in written.items():
        print(f"  wrote {path.relative_to(PROJECT_ROOT)}")

    print("Step 4b — writing the hiring case report...")
    hire_row = hiring[hiring["recommendation"] == "HIRE"]
    at_risk = ledger[ledger["delivery_flag"] == "At risk"]
    hiring_md = [
        "# Hiring case — Media department",
        "",
        "ALL DATA IS MOCK / FICTIONAL. This is a model built on generated data,",
        "not a real hiring decision and not real Darkroom data.",
        "",
        "## Decision rule",
        "",
        "Hire if a department's effective utilization is above the 85% hire trigger",
        "in 3 or more of the last 4 weeks. Effective utilization counts Shadow AI",
        "hours saved as extra capacity.",
        "",
    ]
    if len(hire_row):
        row = hire_row.iloc[0]
        media = dept[dept["department"] == "Media"].iloc[0]
        hiring_md += [
            "## Recommendation: HIRE one Media Analyst",
            "",
            f"- Media billable utilization over the period: {media['billable_utilization'] * 100:.1f}% "
            f"against an 80% target ({media['billable_hours']:,.1f} billable hours / "
            f"{media['capacity_hours']:,.0f} capacity hours).",
            f"- Above 90% in {int(media['weeks_over_90pct'])} of {int(media['weeks'])} weeks.",
            f"- Effective utilization in the last 4 weeks: {row['avg_effective_utilization_last_4'] * 100:.1f}%, "
            f"above the 85% trigger in {int(row['weeks_over_trigger_last_4'])} of 4 weeks.",
            "",
            "## Margin maths (steady-state month, after the 4-week ramp)",
            "",
            f"- New billable hours: {row['new_hire_monthly_billable_hours']:.1f} "
            f"(40 hrs/week x 80% target x 4.333 weeks/month)",
            f"- Monthly revenue: ${row['new_hire_monthly_revenue_usd']:,.2f} "
            f"(at $150/hr billable rate)",
            f"- Monthly cost: ${row['new_hire_monthly_cost_usd']:,.2f} "
            f"($79,040 annual cost / 12, plus 10% overhead)",
            f"- Monthly margin: ${row['monthly_margin_usd']:,.2f}",
            "",
            "## Risk of NOT hiring",
            "",
        ]
        if len(at_risk):
            for _, deal in at_risk.iterrows():
                hiring_md.append(
                    f"- {deal['deal_name']} ({deal['department']}, {deal['stage']}): "
                    f"{deal['weighted_hours']:.1f} weighted hours needed, "
                    f"{deal['window_spare_hours']:.1f} spare hours in its 4-week delivery window. "
                    f"Shortfall: {deal['weighted_hours'] - deal['window_spare_hours']:.1f} hours."
                )
        else:
            hiring_md.append("- No pipeline deal is currently at risk on hours.")
        hiring_md += [
            "",
            "## Risk of hiring",
            "",
            "- If the Negotiation-stage deals slip, the new hire bills below target in the first months.",
            "- The margin above assumes the hire reaches 80% billable utilization after ramp.",
            "- Mitigation: hire against the signed pipeline, not the weighted pipeline.",
            "",
            "## What this report does not claim",
            "",
            "- The Media Analyst role is a planning placeholder, not a real vacancy.",
            "- No real client, employee or deal is named anywhere in this model.",
        ]
    else:
        hiring_md.append("No department meets the hire rule this week. No hire recommended.")
    hiring_path = PROJECT_ROOT / "reports" / "hiring_case_marketplace.md"
    hiring_path.write_text("\n".join(hiring_md), encoding="utf-8")
    print(f"  wrote {hiring_path.relative_to(PROJECT_ROOT)}")

    print("Step 5 — building the DuckDB warehouse...")
    db_path = build_warehouse()
    print(f"  wrote {db_path.relative_to(PROJECT_ROOT)}")

    print("Step 6 — weekly AI summary...")
    mode, text = weekly_summary(weekly, dept, hiring)
    summary_path = PROJECT_ROOT / "reports" / "ai_weekly_summary.md"
    summary_path.write_text(text, encoding="utf-8")
    print(f"  mode: {mode} — wrote {summary_path.relative_to(PROJECT_ROOT)}")

    print()
    print("\n".join(summary_lines))
    print()
    print("Done. Next: streamlit run app/dashboard.py")


if __name__ == "__main__":
    main()
