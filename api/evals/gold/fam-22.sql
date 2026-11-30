-- fam-22: Which hours are busiest on Saturdays?

SELECT extract(hour FROM created_at AT TIME ZONE 'America/Denver')::int || ':00'
FROM orders
WHERE state = 'completed'
  AND extract(isodow FROM created_at AT TIME ZONE 'America/Denver') = 6
  AND created_at >= timestamp '2026-01-01' AT TIME ZONE 'America/Denver'
GROUP BY 1
ORDER BY count(*) DESC
LIMIT 1
