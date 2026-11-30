-- fam-67: How much did orders with the Lunch 20 discount add up to?

SELECT sum(gross_sales_cents - discount_cents)
FROM orders
WHERE state = 'completed'
  AND discount_name = 'Lunch 20'
