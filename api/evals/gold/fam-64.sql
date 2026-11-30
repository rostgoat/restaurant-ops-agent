-- fam-64: Do people tip more on catering orders than on regular ones?

WITH catering AS (
  SELECT DISTINCT oi.order_id
  FROM order_items oi
  JOIN items i ON i.id = oi.item_id
  JOIN categories c ON c.id = i.category_id
  WHERE c.name = 'Catering'
)
SELECT round(100.0 * sum(tip_cents) / sum(gross_sales_cents), 1)
FROM orders o
WHERE o.state = 'completed'
  AND o.channel IN ('in_store', 'square_online')
  AND o.id IN (SELECT order_id FROM catering)
  AND o.created_at >= timestamp '2026-07-01' AT TIME ZONE 'America/Chicago'
  AND o.created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
