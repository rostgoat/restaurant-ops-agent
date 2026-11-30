-- fam-57: How many bowls did we sell on the last three Mondays?

SELECT sum(oi.quantity)
FROM order_items oi
JOIN orders o ON o.id = oi.order_id
JOIN items i ON i.id = oi.item_id
JOIN categories c ON c.id = i.category_id
WHERE o.state = 'completed'
  AND c.name = 'Vermicelli Bowls'
  AND (o.created_at AT TIME ZONE 'America/Chicago')::date IN ('2026-10-05', '2026-10-12', '2026-10-19')
