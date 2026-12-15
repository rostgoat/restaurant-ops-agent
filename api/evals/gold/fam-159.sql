-- fam-159: What do the tips on online orders add up to?

SELECT sum(tip_cents)
FROM orders
WHERE state = 'completed'
  AND channel = 'square_online'
