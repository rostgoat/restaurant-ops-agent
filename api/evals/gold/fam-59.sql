-- fam-59: Which menu items haven't sold at all this month?

SELECT count(*)
FROM items i
WHERE i.is_active
  AND NOT EXISTS (
    SELECT 1
    FROM order_items oi
    JOIN orders o ON o.id = oi.order_id
    WHERE oi.item_id = i.id
      AND o.state = 'completed'
      AND o.created_at >= timestamp '2026-10-19' AT TIME ZONE 'America/Chicago'
      AND o.created_at <  '2026-10-24T15:00:00Z'
  )
