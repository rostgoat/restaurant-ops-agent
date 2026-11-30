-- fam-52: Which day of the week brings in the most? I think it's Friday but I've never checked.

SELECT to_char(created_at AT TIME ZONE 'America/Denver', 'FMDay')
FROM orders
WHERE state = 'completed'
  AND created_at >= timestamp '2026-01-01' AT TIME ZONE 'America/Denver'
GROUP BY 1
ORDER BY sum(gross_sales_cents) DESC
LIMIT 1
