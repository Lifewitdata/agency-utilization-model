"""Generate all mock data for the Darkroom utilization model.

Everything in data/raw/ is FICTIONAL. It is generated here with a fixed
seed (42), so every run produces the same files. There are no real
Darkroom clients, employees, deals or hours in this project. The names,
rates and MRR figures are invented for the model only.

PLANTED KEY FINDING (documented, not hidden):
    The Media department is over-utilised. Its billable utilization is
    set around 91% of capacity, against the 80% target in
    config/assumptions.yaml, and it stays above the 90% over-utilization
    threshold in most weeks. The other three departments sit at
    72-78%. That is why the hiring case in src/hiring_case.py
    recommends one Media Analyst hire, and why the Media
    effective utilization stays above the 85% hire trigger even after
    Shadow AI hours are counted as extra capacity.

Run:  python -m src.generate_data.py   (from the project root)
"""

import random
from pathlib import Path

import pandas as pd

SEED = 42
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW = PROJECT_ROOT / "data" / "raw"

# ---------------------------------------------------------------------------
# Roster: 24 fictional staff, 6 per department. MDs manage a department;
# they are named here but are not billable roster rows themselves.
# ---------------------------------------------------------------------------
MANAGING_DIRECTORS = {
    "Marketplace": "Anita Desai",
    "Creative": "Marcus Bell",
    "Media": "Sofia Reyes",
    "Data": "James Okafor",
}

# name, department, role, seniority, cost $/hr, billable $/hr
ROSTER_SPEC = [
    ("Lena Ortiz", "Marketplace", "Senior Marketplace Manager", "senior", 62, 210),
    ("Tom Becker", "Marketplace", "Marketplace Manager", "mid", 48, 175),
    ("Aisha Khan", "Marketplace", "Marketplace Analyst", "junior", 34, 140),
    ("Diego Fuentes", "Marketplace", "Marketplace Analyst", "junior", 34, 140),
    ("Grace Liu", "Marketplace", "Senior Marketplace Analyst", "senior", 55, 190),
    ("Omar Haddad", "Marketplace", "Marketplace Manager", "mid", 48, 175),
    ("Nina Petrova", "Creative", "Creative Director", "senior", 70, 230),
    ("Sam Whitaker", "Creative", "Senior Designer", "senior", 58, 200),
    ("Zoe Almeida", "Creative", "Designer", "mid", 45, 165),
    ("Ben Carter", "Creative", "Copywriter", "mid", 44, 160),
    ("Maya Singh", "Creative", "Designer", "junior", 33, 135),
    ("Leo Moreau", "Creative", "Motion Designer", "mid", 47, 170),
    ("Rachel Kim", "Media", "Senior Media Buyer", "senior", 60, 205),
    ("Alex Novak", "Media", "Media Buyer", "mid", 48, 175),
    ("Priya Nair", "Media", "Media Analyst", "junior", 35, 145),
    ("Chris Doyle", "Media", "Senior Media Analyst", "senior", 56, 195),
    ("Sofia Marques", "Media", "Media Buyer", "mid", 47, 170),
    ("Dan Osei", "Media", "Media Analyst", "junior", 34, 140),
    ("Elena Rossi", "Data", "Senior Data Analyst", "senior", 62, 210),
    ("Vikram Mehta", "Data", "Data Analyst", "mid", 48, 175),
    ("Hannah Cole", "Data", "Data Engineer", "mid", 52, 185),
    ("Yusuf Ali", "Data", "Junior Data Analyst", "junior", 33, 135),
    ("Clara Jensen", "Data", "Senior Data Scientist", "senior", 66, 220),
    ("Noah Park", "Data", "Analytics Engineer", "mid", 50, 180),
]

# Target billable fraction of the 40-hour week, by department.
# Media is the planted finding: ~0.91 vs the 0.80 target.
BILLABLE_FRACTION = {
    "Marketplace": 0.76,
    "Creative": 0.78,
    "Media": 0.91,
    "Data": 0.72,
}

# client name, department, MRR at period start $, expansion $, contraction $, churn $
CLIENTS_SPEC = [
    ("Aurora Skincare", "Marketplace", 52000, 4000, 0, 0),
    ("Beacon Outdoors", "Marketplace", 46000, 2000, 1000, 0),
    ("Copper Kitchen", "Marketplace", 38000, 0, 2000, 0),
    ("Fern & Fable", "Creative", 44000, 3000, 0, 0),
    ("Juniper Home", "Creative", 36000, 1500, 500, 0),
    ("Northlight Apparel", "Creative", 41000, 0, 0, 3000),
    ("Harbor & Co", "Media", 58000, 5000, 0, 0),
    ("Solstice Fitness", "Media", 49000, 2500, 1500, 0),
    ("Velvet Pet Co", "Media", 42000, 1000, 0, 0),
    ("Atlas Coffee", "Data", 33000, 2000, 0, 0),
    ("Bluebird Travel", "Data", 39000, 0, 1000, 2000),
    ("Cascade Toys", "Data", 31000, 1200, 0, 0),
]

# deal name, prospect, department, stage, amount $, hours required,
# expected close week (Monday date), owner, source
PIPELINE_SPEC = [
    ("Marketplace launch — Aurora Skincare", "Aurora Skincare", "Marketplace", "Negotiation", 120000, 320, "2026-11-02", "Lena Ortiz", "Inbound"),
    ("Q4 marketplace sprint — Beacon Outdoors", "Beacon Outdoors", "Marketplace", "Proposal", 85000, 240, "2026-11-09", "Tom Becker", "Referral"),
    ("Holiday marketplace build — Copper Kitchen", "Copper Kitchen", "Marketplace", "Discovery", 60000, 180, "2026-11-16", "Grace Liu", "Inbound"),
    ("New marketplace client — Drift Goods", "Drift Goods", "Marketplace", "Prospecting", 95000, 260, "2026-11-23", "Omar Haddad", "Outbound"),
    ("Brand refresh — Fern & Fable", "Fern & Fable", "Creative", "Negotiation", 90000, 280, "2026-11-02", "Nina Petrova", "Existing client"),
    ("Campaign creative — Juniper Home", "Juniper Home", "Creative", "Proposal", 55000, 160, "2026-11-09", "Sam Whitaker", "Existing client"),
    ("Product launch creative — Lumen Labs", "Lumen Labs", "Creative", "Discovery", 70000, 200, "2026-11-16", "Zoe Almeida", "Inbound"),
    ("Social creative retainer — Pico Foods", "Pico Foods", "Creative", "Prospecting", 48000, 140, "2026-11-23", "Ben Carter", "Outbound"),
    ("Paid media scale-up — Harbor & Co", "Harbor & Co", "Media", "Negotiation", 180000, 300, "2026-11-02", "Rachel Kim", "Existing client"),
    ("Creator campaign — Solstice Fitness", "Solstice Fitness", "Media", "Proposal", 110000, 260, "2026-11-09", "Alex Novak", "Existing client"),
    ("Media mix test — Velvet Pet Co", "Velvet Pet Co", "Media", "Discovery", 65000, 180, "2026-11-16", "Chris Doyle", "Existing client"),
    ("New media client — North Peak Gear", "North Peak Gear", "Media", "Prospecting", 140000, 320, "2026-11-23", "Sofia Marques", "Outbound"),
    ("Media audit — Field & Stream Co", "Field & Stream Co", "Media", "Proposal", 40000, 120, "2026-11-09", "Priya Nair", "Inbound"),
    ("Reporting automation — Atlas Coffee", "Atlas Coffee", "Data", "Negotiation", 75000, 220, "2026-11-02", "Elena Rossi", "Existing client"),
    ("Dashboard rebuild — Bluebird Travel", "Bluebird Travel", "Data", "Proposal", 68000, 200, "2026-11-09", "Vikram Mehta", "Existing client"),
    ("Attribution model — Cascade Toys", "Cascade Toys", "Data", "Discovery", 92000, 260, "2026-11-16", "Clara Jensen", "Inbound"),
    ("Data warehouse scoping — Halo Bank", "Halo Bank", "Data", "Prospecting", 150000, 300, "2026-11-23", "Hannah Cole", "Outbound"),
    ("Weekly CEO metrics pack — Harbor & Co", "Harbor & Co", "Data", "Won", 30000, 80, "2026-10-26", "Noah Park", "Existing client"),
    ("Marketplace audit — Drift Goods", "Drift Goods", "Marketplace", "Lost", 45000, 120, "2026-10-19", "Aisha Khan", "Outbound"),
    ("Creative sprint — Pico Foods", "Pico Foods", "Creative", "Won", 38000, 110, "2026-10-26", "Maya Singh", "Inbound"),
]

STAGE_WEIGHTS = {
    "Prospecting": 0.10,
    "Discovery": 0.25,
    "Proposal": 0.50,
    "Negotiation": 0.75,
    "Won": 1.00,
    "Lost": 0.00,
}

# task name, department, task type, hours saved per week, staff affected, status
SHADOW_SPEC = [
    ("Weekly CEO metrics pack", "Marketplace", "Reporting automation", 6, 4, "Live"),
    ("Marketplace listing QA checks", "Marketplace", "QA automation", 4, 3, "Live"),
    ("Competitor price watch summary", "Marketplace", "Research summary", 3, 2, "Live"),
    ("Campaign performance digest", "Marketplace", "Reporting automation", 5, 3, "Live"),
    ("Creative brief first drafts", "Creative", "Drafting", 7, 4, "Live"),
    ("Ad copy variants", "Creative", "Drafting", 5, 3, "Live"),
    ("Asset tagging and search", "Creative", "QA automation", 3, 2, "Pilot"),
    ("Brand guideline checks", "Creative", "QA automation", 2, 2, "Pilot"),
    ("Media pacing checks", "Media", "Reporting automation", 5, 3, "Live"),
    ("Creator shortlist drafts", "Media", "Research summary", 4, 2, "Live"),
    ("Weekly spend anomaly flags", "Media", "QA automation", 3, 2, "Live"),
    ("Post-campaign summary drafts", "Media", "Drafting", 2, 2, "Pilot"),
    ("SQL query first drafts", "Data", "Drafting", 6, 3, "Live"),
    ("Dashboard annotation summaries", "Data", "Reporting automation", 4, 2, "Live"),
    ("Data quality flag triage", "Data", "QA automation", 5, 3, "Live"),
    ("Meeting notes to action lists", "Data", "Research summary", 2, 2, "Pilot"),
]

WEEKS = pd.date_range("2026-09-07", periods=8, freq="W-MON")


def build_roster() -> pd.DataFrame:
    rows = []
    for i, (name, dept, role, seniority, cost, billable) in enumerate(ROSTER_SPEC, start=1):
        rows.append(
            {
                "employee_id": f"E{i:03d}",
                "name": name,
                "department": dept,
                "managing_director": MANAGING_DIRECTORS[dept],
                "role": role,
                "seniority": seniority,
                "weekly_capacity_hours": 40,
                "cost_rate_usd_per_hr": cost,
                "billable_rate_usd_per_hr": billable,
                "start_date": "2024-03-01" if seniority == "senior" else "2025-01-15",
                "employment_type": "Full-time",
            }
        )
    return pd.DataFrame(rows)


def build_time_log(roster: pd.DataFrame) -> pd.DataFrame:
    rng = random.Random(SEED)
    rate = roster.set_index("employee_id")["billable_rate_usd_per_hr"].to_dict()
    dept_of = roster.set_index("employee_id")["department"].to_dict()
    rows = []
    for _, person in roster.iterrows():
        for week in WEEKS:
            frac = BILLABLE_FRACTION[person["department"]] + rng.gauss(0, 0.03)
            frac = min(0.98, max(0.55, frac))
            billable = round(40 * frac, 1)
            internal = round(rng.uniform(1.5, 2.5), 1)
            non_billable = round(40 - billable - internal, 1)
            # Small write-off on some weeks: billed at 95% of the standard rate.
            discount = 0.05 if rng.random() < 0.25 else 0.0
            billed = round(billable * rate[person["employee_id"]] * (1 - discount), 2)
            rows.append(
                {
                    "week_start": week.strftime("%Y-%m-%d"),
                    "employee_id": person["employee_id"],
                    "department": dept_of[person["employee_id"]],
                    "billable_hours": billable,
                    "non_billable_hours": non_billable,
                    "internal_hours": internal,
                    "total_hours": 40.0,
                    "billed_amount_usd": billed,
                }
            )
    return pd.DataFrame(rows)


def build_clients() -> pd.DataFrame:
    rows = []
    for i, (name, dept, start, expansion, contraction, churn) in enumerate(CLIENTS_SPEC, start=1):
        current = start + expansion - contraction - churn
        nrr = round((start + expansion - contraction - churn) / start * 100, 1)
        rows.append(
            {
                "client_id": f"C{i:03d}",
                "client_name": name,
                "department": dept,
                "managing_director": MANAGING_DIRECTORS[dept],
                "monthly_mrr_usd": current,
                "mrr_start_usd": start,
                "expansion_usd": expansion,
                "contraction_usd": contraction,
                "churn_usd": churn,
                "nrr_pct": nrr,
                "status": "Active",
                "start_date": "2025-06-01",
            }
        )
    return pd.DataFrame(rows)


def build_pipeline() -> pd.DataFrame:
    rows = []
    for i, (deal, prospect, dept, stage, amount, hours, close_week, owner, source) in enumerate(
        PIPELINE_SPEC, start=1
    ):
        prob = STAGE_WEIGHTS[stage]
        rows.append(
            {
                "deal_id": f"D{i:03d}",
                "deal_name": deal,
                "prospect_client": prospect,
                "department": dept,
                "stage": stage,
                "amount_usd": amount,
                "probability": prob,
                "weighted_amount_usd": round(amount * prob, 2),
                "hours_required": hours,
                "weighted_hours": round(hours * prob, 1),
                "expected_close_week": close_week,
                "owner": owner,
                "source": source,
            }
        )
    return pd.DataFrame(rows)


def build_shadow_tasks() -> pd.DataFrame:
    rows = []
    for i, (task, dept, task_type, saved, staff, status) in enumerate(SHADOW_SPEC, start=1):
        rows.append(
            {
                "task_id": f"S{i:03d}",
                "task_name": task,
                "department": dept,
                "task_type": task_type,
                "hours_saved_per_week": saved,
                "staff_affected": staff,
                "status": status,
                "started_week": "2026-09-07",
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    roster = build_roster()
    time_log = build_time_log(roster)
    clients = build_clients()
    pipeline = build_pipeline()
    shadow = build_shadow_tasks()

    roster.to_csv(RAW / "roster.csv", index=False)
    time_log.to_csv(RAW / "time_log.csv", index=False)
    clients.to_csv(RAW / "clients.csv", index=False)
    pipeline.to_csv(RAW / "pipeline.csv", index=False)
    shadow.to_csv(RAW / "shadow_tasks.csv", index=False)

    for name, frame in [
        ("roster.csv", roster),
        ("time_log.csv", time_log),
        ("clients.csv", clients),
        ("pipeline.csv", pipeline),
        ("shadow_tasks.csv", shadow),
    ]:
        print(f"wrote data/raw/{name}: {len(frame)} rows")
    media = time_log[time_log["department"] == "Media"]
    print(
        "planted finding — Media billable utilization: "
        f"{media['billable_hours'].sum() / (len(media) * 40) * 100:.1f}% "
        f"({media['billable_hours'].sum():.1f} billable hours / "
        f"{len(media) * 40} capacity hours)"
    )


if __name__ == "__main__":
    main()
