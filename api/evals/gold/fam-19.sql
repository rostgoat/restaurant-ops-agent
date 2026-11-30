-- fam-19: Who used the staff discount the most this month?

SELECT count(*)
FROM orders
WHERE state = 'completed'
  AND discount_name = 'Staff'
  AND created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Denver'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Denver'
