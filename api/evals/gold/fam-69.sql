-- fam-69: Is the stamp card worth it? How many free drinks did we give away and did those customers come back more?

SELECT count(*)
FROM orders
WHERE state = 'completed'
  AND discount_name = 'Free Drink Reward'
  AND created_at >= timestamp '2026-07-01' AT TIME ZONE 'America/Denver'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Denver'
