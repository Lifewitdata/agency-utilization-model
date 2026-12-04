"""Load and validate the mock CSVs in data/raw/.

Every file is checked for its required columns, for missing values in
key fields, and for dates that parse. A bad file fails loudly here
instead of producing a wrong utilization number downstream.
"""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW = PROJECT_ROOT / "data" / "raw"

REQUIRED_COLUMNS = {
    "roster.csv": ["employee_id", "name", "department", "managing_director",
                   "weekly_capacity_hours", "billable_rate_usd_per_hr"],
    "time_log.csv": ["week_start", "employee_id", "department", "billable_hours",
                     "non_billable_hours", "internal_hours", "total_hours",
                     "billed_amount_usd"],
    "clients.csv": ["client_id", "client_name", "department", "monthly_mrr_usd",
                    "mrr_start_usd", "expansion_usd", "contraction_usd",
                    "churn_usd", "nrr_pct"],
    "pipeline.csv": ["deal_id", "deal_name", "department", "stage", "amount_usd",
                     "probability", "weighted_amount_usd", "hours_required",
                     "weighted_hours", "expected_close_week"],
    "shadow_tasks.csv": ["task_id", "task_name", "department",
                         "hours_saved_per_week", "status"],
}


def load_all(raw_dir: Path = RAW) -> dict[str, pd.DataFrame]:
    """Read all five raw CSVs and validate them. Returns a dict of DataFrames."""
    frames: dict[str, pd.DataFrame] = {}
    for filename, columns in REQUIRED_COLUMNS.items():
        path = raw_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"missing raw file: {path} (run generate_data.py first)")
        frame = pd.read_csv(path)
        missing = [c for c in columns if c not in frame.columns]
        if missing:
            raise ValueError(f"{filename} is missing columns: {missing}")
        key_cols = [c for c in columns if c in ("employee_id", "client_id", "deal_id", "task_id", "week_start")]
        if key_cols and frame[key_cols].isna().any().any():
            raise ValueError(f"{filename} has missing values in key columns {key_cols}")
        if len(frame) == 0:
            raise ValueError(f"{filename} is empty")
        frames[filename.replace(".csv", "")] = frame

    # Dates must parse.
    pd.to_datetime(frames["time_log"]["week_start"])
    pd.to_datetime(frames["pipeline"]["expected_close_week"])

    # Time log hours must add up: billable + non-billable + internal = total.
    log = frames["time_log"]
    check = (log["billable_hours"] + log["non_billable_hours"] + log["internal_hours"]
             - log["total_hours"]).abs()
    if (check > 0.11).any():
        raise ValueError("time_log hours do not add up to total_hours on some rows")

    # Every time-log employee must exist on the roster.
    unknown = set(log["employee_id"]) - set(frames["roster"]["employee_id"])
    if unknown:
        raise ValueError(f"time_log has unknown employees: {sorted(unknown)}")
    return frames
