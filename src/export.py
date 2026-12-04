"""Export cleaned and calculated outputs.

Writes:
- data/processed/weekly_utilization.csv
- data/processed/capacity_by_md.csv
- data/processed/pipeline_forecast.csv
- data/processed/hiring_case.csv
- data/processed/deal_ledger.csv
- reports/weekly_utilization.xlsx (one sheet per table, plus a Summary sheet)
- reports/ai_weekly_summary.md (written by run_weekly.py, not here)

All money figures come from the same weekly frame, so the Excel pack
ties to the CSVs and to the reconciliation test.
"""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED = PROJECT_ROOT / "data" / "processed"
REPORTS = PROJECT_ROOT / "reports"


def export_all(tables: dict[str, pd.DataFrame]) -> dict[str, Path]:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}

    csv_names = {
        "weekly_utilization": "weekly_utilization.csv",
        "capacity_by_md": "capacity_by_md.csv",
        "pipeline_forecast": "pipeline_forecast.csv",
        "hiring_case": "hiring_case.csv",
        "deal_ledger": "deal_ledger.csv",
        "department_summary": "department_summary.csv",
        "open_roles": "open_roles.csv",
    }
    for key, filename in csv_names.items():
        if key in tables:
            path = PROCESSED / filename
            tables[key].to_csv(path, index=False)
            written[key] = path

    # Excel pack.
    xlsx_path = REPORTS / "weekly_utilization.xlsx"
    sheet_names = {
        "weekly_utilization": "Weekly utilization",
        "department_summary": "Department summary",
        "capacity_by_md": "Capacity by MD",
        "pipeline_forecast": "Pipeline forecast",
        "hiring_case": "Hiring case",
        "deal_ledger": "Deal ledger",
        "open_roles": "Open roles",
    }
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        summary = tables.get("summary_text")
        if summary is not None:
            pd.DataFrame({"Summary": summary.split("\n")}).to_excel(
                writer, sheet_name="Summary", index=False
            )
        for key, sheet in sheet_names.items():
            if key in tables:
                tables[key].to_excel(writer, sheet_name=sheet, index=False)
    written["excel"] = xlsx_path
    return written
