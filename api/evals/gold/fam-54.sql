-- fam-54: How many orders do we do per hour on a Saturday?

WITH h AS (
  SELECT (created_at AT TIME ZONE 'America/Chicago')::date AS day,
         extract(hour FROM created_at AT TIME ZONE 'America/Chicago') AS hr,
         count(*) AS n
  FROM orders
  WHERE state = 'completed'
    AND extract(isodow FROM created_at AT TIME ZONE 'America/Chicago') = 6
    AND created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Chicago'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
  GROUP BY 1, 2
)
SELECT round(avg(n)) FROM h
