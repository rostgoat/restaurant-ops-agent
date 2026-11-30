-- fam-55: What did it cost us to make what we sold last month?

SELECT sum(oi.quantity * i.cost_cents)
FROM order_items oi
JOIN orders o ON o.id = oi.order_id
JOIN items i ON i.id = oi.item_id
WHERE o.state = 'completed'
  AND o.created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Chicago'
  AND o.created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
