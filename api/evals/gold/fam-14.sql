-- fam-14: How much did DoorDash promotions cost us in October?

SELECT sum(discount_cents)
FROM orders
WHERE state = 'completed'
  AND channel = 'doordash'
  AND discount_name = 'Marketplace Promo'
  AND created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Chicago'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
