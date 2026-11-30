-- fam-16: How many chargebacks did we get this week?

SELECT count(*)
FROM payments p
JOIN orders o ON o.id = p.order_id
WHERE p.refunded_amount_cents > 0
  AND o.created_at >= timestamp '2026-10-12' AT TIME ZONE 'America/Chicago'
  AND o.created_at <  timestamp '2026-10-19' AT TIME ZONE 'America/Chicago'
