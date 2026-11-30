-- fam-53: Are drink sales trending down compared with last quarter?

WITH li AS (
  SELECT oi.total_cents, o.created_at
  FROM order_items oi
  JOIN orders o ON o.id = oi.order_id
  JOIN items i ON i.id = oi.item_id
  JOIN categories c ON c.id = i.category_id
  WHERE o.state = 'completed'
    AND c.name IN ('Signature Drinks', 'House Favorites', 'Matcha', 'Seasonal Specials', 'Bubble Tea', 'Flights')
)
SELECT round(100.0 * (sum(total_cents) FILTER (WHERE created_at >= timestamp '2026-07-01' AT TIME ZONE 'America/Denver'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Denver')
                    - sum(total_cents) FILTER (WHERE created_at >= timestamp '2026-04-01' AT TIME ZONE 'America/Denver'
  AND created_at <  timestamp '2026-07-01' AT TIME ZONE 'America/Denver'))
             / sum(total_cents) FILTER (WHERE created_at >= timestamp '2026-04-01' AT TIME ZONE 'America/Denver'
  AND created_at <  timestamp '2026-07-01' AT TIME ZONE 'America/Denver'), 1)
FROM li
