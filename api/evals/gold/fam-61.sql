-- fam-61: How much of last week's tips came from online orders?

SELECT round(100.0 * sum(tip_cents) FILTER (WHERE channel = 'square_online') / sum(tip_cents), 1)
FROM orders
WHERE state = 'completed'
  AND created_at >= timestamp '2026-10-12' AT TIME ZONE 'America/Chicago'
  AND created_at <  timestamp '2026-10-19' AT TIME ZONE 'America/Chicago'
