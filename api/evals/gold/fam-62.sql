-- fam-62: How much tip did staff lose because tips are suggested after the Lunch 20 discount?

SELECT round(sum(tip_cents::numeric * discount_cents / (gross_sales_cents - discount_cents)))
FROM orders
WHERE state = 'completed'
  AND discount_name = 'Lunch 20'
  AND tip_cents > 0
  AND gross_sales_cents > discount_cents
