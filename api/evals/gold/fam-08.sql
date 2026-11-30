-- fam-08: Why are Wednesdays and Thursdays so slow compared to the weekend?

WITH d AS (
  SELECT (created_at AT TIME ZONE 'America/Chicago')::date AS day,
         extract(isodow FROM created_at AT TIME ZONE 'America/Chicago') AS dow,
         count(*) AS n
  FROM orders
  WHERE state = 'completed'
    AND created_at >= timestamp '2026-01-01' AT TIME ZONE 'America/Chicago'
    AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
  GROUP BY 1, 2
)
SELECT round(100.0 * (avg(n) FILTER (WHERE dow IN (5, 6, 7)) - avg(n) FILTER (WHERE dow IN (3, 4)))
  / avg(n) FILTER (WHERE dow IN (5, 6, 7)), 1)
FROM d
