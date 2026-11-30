-- fam-04: What share of sales was drinks each month this year? It feels like it dropped.

WITH li AS (
  SELECT oi.total_cents, c.name AS category
  FROM order_items oi
  JOIN orders o ON o.id = oi.order_id
  JOIN items i ON i.id = oi.item_id
  JOIN categories c ON c.id = i.category_id
  WHERE o.state = 'completed'
    AND o.created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Denver'
  AND o.created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Denver'
)
SELECT round(100.0 * sum(total_cents) FILTER (WHERE category IN
  ('Signature Drinks', 'House Favorites', 'Matcha', 'Seasonal Specials', 'Bubble Tea', 'Flights'))
  / sum(total_cents), 1)
FROM li
