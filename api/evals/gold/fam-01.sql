-- fam-01: How many DoorDash refund adjustments hit us last month and what did they add up to?

SELECT sum(p.refunded_amount_cents)
FROM payments p
JOIN orders o ON o.id = p.order_id
WHERE o.channel = 'doordash'
  AND p.refunded_amount_cents > 0
  AND o.created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Chicago'
  AND o.created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
