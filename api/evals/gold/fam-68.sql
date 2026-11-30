-- fam-68: Which number do I give my accountant, gross sales or net sales?

SELECT sum(o.gross_sales_cents) - sum(o.discount_cents) - coalesce(sum(r.refunded), 0)
FROM orders o
LEFT JOIN (
  SELECT order_id, sum(refunded_amount_cents) AS refunded
  FROM payments
  GROUP BY order_id
) r ON r.order_id = o.id
WHERE o.state = 'completed'
  AND o.created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Chicago'
  AND o.created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
