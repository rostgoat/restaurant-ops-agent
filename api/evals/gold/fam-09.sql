-- fam-09: How did last Halloween do compared with a normal Friday?

SELECT sum(gross_sales_cents)
FROM orders
WHERE state = 'completed'
  AND (created_at AT TIME ZONE 'America/Chicago')::date = '2025-10-31'
