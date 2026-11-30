-- fam-21: What's our daily average on weekdays versus weekends?

WITH d AS (
  SELECT (created_at AT TIME ZONE 'America/Denver')::date AS day,
         extract(isodow FROM created_at AT TIME ZONE 'America/Denver') AS dow,
         sum(gross_sales_cents) AS sales
  FROM orders
  WHERE state = 'completed'
    AND created_at >= timestamp '2026-09-01' AT TIME ZONE 'America/Denver'
  AND created_at <  timestamp '2026-10-01' AT TIME ZONE 'America/Denver'
  GROUP BY 1, 2
)
SELECT round(avg(sales) FILTER (WHERE dow <= 5)) FROM d
