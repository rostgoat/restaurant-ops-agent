-- fam-11: Which menu items make us the most money?

SELECT i.name
FROM order_items oi
JOIN orders o ON o.id = oi.order_id
JOIN items i ON i.id = oi.item_id
WHERE o.state = 'completed'
  AND o.created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Chicago'
  AND o.created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
GROUP BY i.name
ORDER BY sum(oi.quantity * (oi.unit_price_cents * (1 - CASE
    WHEN o.channel = 'doordash'  AND o.fulfillment_type = 'delivery' THEN 0.25
    WHEN o.channel = 'doordash'                                      THEN 0.15
    WHEN o.channel = 'uber_eats' AND o.fulfillment_type = 'delivery' THEN 0.30
    WHEN o.channel = 'uber_eats'                                     THEN 0.15
    WHEN o.channel = 'grubhub'   AND o.fulfillment_type = 'delivery' THEN 0.20
    WHEN o.channel = 'grubhub'                                       THEN 0.10
    ELSE 0 END) - i.cost_cents)) DESC
LIMIT 1
