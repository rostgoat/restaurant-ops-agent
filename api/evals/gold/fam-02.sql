-- fam-02: Have our guest counts dropped since September?

WITH m AS (
  SELECT count(*) FILTER (WHERE created_at >= timestamp '2026-08-01' AT TIME ZONE 'America/Chicago'
  AND created_at <  timestamp '2026-09-01' AT TIME ZONE 'America/Chicago') AS aug,
         count(*) FILTER (WHERE created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Chicago'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago') AS sep
  FROM orders
  WHERE state = 'completed'
)
SELECT round(100.0 * (sep - aug) / aug, 1) FROM m
