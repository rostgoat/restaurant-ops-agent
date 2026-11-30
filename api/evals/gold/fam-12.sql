-- fam-12: What's our food cost percentage this quarter?

SELECT round(100.0 * sum(oi.quantity * i.cost_cents) / sum(oi.total_cents), 1)
FROM order_items oi
JOIN orders o ON o.id = oi.order_id
JOIN items i ON i.id = oi.item_id
WHERE o.state = 'completed'
  AND o.created_at >= timestamp '2026-07-01' AT TIME ZONE 'America/Chicago'
  AND o.created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
