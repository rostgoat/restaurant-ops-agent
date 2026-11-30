-- fam-60: How much did we collect in card tips last week?

SELECT sum(p.tip_cents)
FROM payments p
WHERE p.card_brand IS NOT NULL
  AND p.status = 'completed'
  AND p.created_at >= timestamp '2026-10-12' AT TIME ZONE 'America/Denver'
  AND p.created_at <  timestamp '2026-10-19' AT TIME ZONE 'America/Denver'
