-- fam-06: Are we down from last year? By how much this month?

WITH y AS (
  SELECT sum(gross_sales_cents) FILTER (WHERE created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Chicago'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago') AS this_year,
         sum(gross_sales_cents) FILTER (WHERE created_at >= timestamp '2025-09-01' AT TIME ZONE 'America/Chicago'
  AND created_at <  timestamp '2025-10-01' AT TIME ZONE 'America/Chicago') AS last_year
  FROM orders
  WHERE state = 'completed'
)
SELECT round(100.0 * (this_year - last_year) / last_year, 1) FROM y
