-- fam-03: Which customers got something taken off the bill more than twice this month?

SELECT count(*)
FROM (
  SELECT customer_id
  FROM orders
  WHERE state = 'completed'
    AND customer_id IS NOT NULL
    AND discount_name = 'Manager Comp'
    AND created_at >= timestamp '2026-01-01' AT TIME ZONE 'America/Chicago'
    AND created_at <  '2026-10-24T15:00:00Z'
  GROUP BY customer_id
  HAVING count(*) > 2
) repeaters
