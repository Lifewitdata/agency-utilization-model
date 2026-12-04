-- 02_utilization_weekly.sql — weekly utilization per department.
-- Depends on 01_staging.sql. Billed revenue here must tie to
-- SUM(billed_amount_usd) in stg_time_log; see tests/test_reconciliation.py.

CREATE OR REPLACE TABLE utilization_weekly AS
SELECT
    t.week_start,
    t.department,
    COUNT(DISTINCT t.employee_id) AS staff_count,
    SUM(t.billable_hours) AS billable_hours,
    SUM(t.non_billable_hours) AS non_billable_hours,
    SUM(t.total_hours) AS total_hours,
    COUNT(DISTINCT t.employee_id) * 40 AS capacity_hours,
    SUM(t.billable_hours) / (COUNT(DISTINCT t.employee_id) * 40) AS billable_utilization,
    SUM(t.billed_amount_usd) AS billed_revenue_usd,
    SUM(t.billed_amount_usd)
        / NULLIF(SUM(t.billable_hours * r.billable_rate_usd_per_hr), 0) AS realization
FROM stg_time_log t
JOIN stg_roster r USING (employee_id)
GROUP BY t.week_start, t.department
ORDER BY t.week_start, t.department;

CREATE OR REPLACE TABLE utilization_by_department AS
SELECT
    department,
    COUNT(DISTINCT week_start) AS weeks,
    SUM(billable_hours) AS billable_hours,
    SUM(capacity_hours) AS capacity_hours,
    SUM(billable_hours) / SUM(capacity_hours) AS billable_utilization,
    SUM(billed_revenue_usd) AS billed_revenue_usd,
    SUM(CASE WHEN billable_utilization > 0.90 THEN 1 ELSE 0 END) AS weeks_over_90pct
FROM utilization_weekly
GROUP BY department
ORDER BY billable_utilization DESC;

CREATE OR REPLACE TABLE client_nrr AS
SELECT
    client_id,
    client_name,
    department,
    monthly_mrr_usd,
    (mrr_start_usd + expansion_usd - contraction_usd - churn_usd)
        / mrr_start_usd * 100 AS nrr_pct
FROM stg_clients
ORDER BY nrr_pct;
