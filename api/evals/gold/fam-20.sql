-- fam-20: What were total sales by channel last quarter, for the tax filing?

SELECT sum(gross_sales_cents)
FROM orders
WHERE state = 'completed'
  AND created_at >= timestamp '2026-07-01' AT TIME ZONE 'America/Chicago'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
