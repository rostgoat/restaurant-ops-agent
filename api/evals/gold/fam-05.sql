-- fam-05: How much have we raised prices since last year?

SELECT CASE WHEN count(*) = 0 THEN 'not changed' ELSE 'changed' END
FROM (
  SELECT oi.item_id
  FROM order_items oi
  JOIN orders o ON o.id = oi.order_id
  WHERE o.channel = 'in_store'
  GROUP BY oi.item_id
  HAVING count(DISTINCT oi.unit_price_cents) > 1
) repriced
