-- 03_pipeline_hours.sql — pipeline forecast hours by department and week.
-- Depends on 01_staging.sql. Stage weights match config/assumptions.yaml
-- and src/pipeline_forecast.py: Prospecting 0.10, Discovery 0.25,
-- Proposal 0.50, Negotiation 0.75, Won 1.00, Lost 0.00.

CREATE OR REPLACE TABLE pipeline_forecast AS
SELECT
    expected_close_week,
    department,
    COUNT(*) AS deals,
    SUM(amount_usd) AS pipeline_amount_usd,
    SUM(amount_usd * CASE stage
        WHEN 'Prospecting' THEN 0.10
        WHEN 'Discovery' THEN 0.25
        WHEN 'Proposal' THEN 0.50
        WHEN 'Negotiation' THEN 0.75
        WHEN 'Won' THEN 1.00
        WHEN 'Lost' THEN 0.00
    END) AS weighted_amount_usd,
    SUM(hours_required) AS hours_required,
    SUM(hours_required * CASE stage
        WHEN 'Prospecting' THEN 0.10
        WHEN 'Discovery' THEN 0.25
        WHEN 'Proposal' THEN 0.50
        WHEN 'Negotiation' THEN 0.75
        WHEN 'Won' THEN 1.00
        WHEN 'Lost' THEN 0.00
    END) AS weighted_hours
FROM stg_pipeline
GROUP BY expected_close_week, department
ORDER BY expected_close_week, department;
