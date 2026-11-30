-- fam-63: What share of card orders left no tip?

SELECT round(100.0 * count(*) FILTER (WHERE coalesce(tip_cents, 0) = 0) / count(*), 1)
FROM payments
WHERE card_brand IS NOT NULL
  AND status = 'completed'
  AND created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Denver'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Denver'
