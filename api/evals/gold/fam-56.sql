-- fam-56: Show me what our top ten customers spent each month this year.

SELECT sum(spent)
FROM (
  SELECT customer_id, sum(gross_sales_cents) AS spent
  FROM orders
  WHERE state = 'completed'
    AND customer_id IS NOT NULL
    AND created_at >= timestamp '2026-01-01' AT TIME ZONE 'America/Denver'
    AND created_at <  '2026-10-24T15:00:00Z'
  GROUP BY customer_id
  ORDER BY spent DESC
  LIMIT 10
) top
