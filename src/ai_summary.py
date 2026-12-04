"""Claude weekly summary and recommendation.

Two modes, and the mode is always stated in the output:
1. LIVE — ANTHROPIC_API_KEY is set in .env and the anthropic package
   is installed. The prompt in prompts/weekly_summary.md is sent to
   Claude with the week's numbers, and the reply is saved. The output
   file says "LIVE CLAUDE SUMMARY" and names the model.
2. OFFLINE FALLBACK — no key, or no anthropic package, or the API call
   fails. A template summary is written from the same numbers instead,
   and the file says "OFFLINE FALLBACK — no live Claude call was made"
   at the top. It never claims Claude wrote it.

This matters for honesty: a fallback summary must never be presented
as a Claude summary in an interview or on a resume.
"""

import os
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROMPTS = PROJECT_ROOT / "prompts"


def _load_prompt(name: str) -> str:
    path = PROMPTS / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _fallback_summary(weekly: pd.DataFrame, dept_summary: pd.DataFrame, hiring: pd.DataFrame) -> str:
    latest_week = weekly["week_start"].max()
    latest = weekly[weekly["week_start"] == latest_week]
    lines = [
        "OFFLINE FALLBACK — no live Claude call was made (no API key set).",
        "This summary was generated from the numbers by a template, not by Claude.",
        "",
        f"Weekly utilization summary — week starting {latest_week}",
        "",
    ]
    for _, row in latest.iterrows():
        lines.append(
            f"- {row['department']}: billable utilization "
            f"{row['billable_utilization'] * 100:.1f}%, effective utilization "
            f"{row['effective_utilization'] * 100:.1f}%, billed "
            f"${row['billed_revenue_usd']:,.0f}."
        )
    lines.append("")
    top = dept_summary.iloc[0]
    lines.append(
        f"Key finding: {top['department']} is the most utilised department at "
        f"{top['billable_utilization'] * 100:.1f}% billable utilization over the "
        f"period, against an 80% target, and above 90% in "
        f"{int(top['weeks_over_90pct'])} of {int(top['weeks'])} weeks."
    )
    hires = hiring[hiring["recommendation"] == "HIRE"]
    if len(hires):
        for _, row in hires.iterrows():
            lines.append(
                f"Recommendation: hire one {row['role']} in {row['department']} "
                f"(steady-state monthly margin "
                f"${row['monthly_margin_usd']:,.0f} after ramp)."
            )
    else:
        lines.append("Recommendation: no hire this week.")
    lines.append("")
    lines.append("Set ANTHROPIC_API_KEY in .env to get a live Claude summary instead.")
    return "\n".join(lines)


def _live_summary(prompt: str, numbers: str, model: str = "claude-sonnet-4-5") -> str:
    """One Claude call. Raises on any failure so the caller can fall back."""
    import anthropic  # imported here so the module works without the package

    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    message = client.messages.create(
        model=model,
        max_tokens=800,
        messages=[{"role": "user", "content": prompt + "\n\nNumbers:\n" + numbers}],
    )
    return message.content[0].text


def weekly_summary(
    weekly: pd.DataFrame, dept_summary: pd.DataFrame, hiring: pd.DataFrame
) -> tuple[str, str]:
    """Returns (mode, text) where mode is 'live' or 'offline_fallback'."""
    prompt = _load_prompt("weekly_summary.md")
    numbers = weekly.to_string(index=False)
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        return "offline_fallback", _fallback_summary(weekly, dept_summary, hiring)
    try:
        text = _live_summary(prompt, numbers)
        return "live", "LIVE CLAUDE SUMMARY (model: claude-sonnet-4-5)\n\n" + text
    except Exception as exc:  # noqa: BLE001 — any API failure falls back
        fallback = _fallback_summary(weekly, dept_summary, hiring)
        return "offline_fallback", (
            f"OFFLINE FALLBACK — live Claude call failed ({exc}).\n" + fallback
        )
