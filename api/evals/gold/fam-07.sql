-- fam-07: What do we actually sell between 8 and 9pm on weeknights?

SELECT i.name
FROM order_items oi
JOIN orders o ON o.id = oi.order_id
JOIN items i ON i.id = oi.item_id
WHERE o.state = 'completed'
  AND extract(isodow FROM o.created_at AT TIME ZONE 'America/Chicago') BETWEEN 1 AND 5
  AND extract(hour FROM o.created_at AT TIME ZONE 'America/Chicago') = 20
  AND o.created_at >= timestamp '2026-01-01' AT TIME ZONE 'America/Chicago'
GROUP BY i.name
ORDER BY sum(oi.quantity) DESC
LIMIT 1
