-- fam-58: How much did the lunch menu bring in last month?

SELECT sum(gross_sales_cents)
FROM orders
WHERE state = 'completed'
  AND extract(hour FROM created_at AT TIME ZONE 'America/Chicago') BETWEEN 11 AND 13
  AND created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Chicago'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
