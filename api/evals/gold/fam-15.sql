-- fam-15: What did we actually keep from Uber Eats orders after fees last month?

SELECT round(sum(gross_sales_cents * CASE WHEN fulfillment_type = 'delivery' THEN 0.70 ELSE 0.85 END
           - discount_cents))
FROM orders
WHERE state = 'completed'
  AND channel = 'uber_eats'
  AND created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Chicago'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Chicago'
