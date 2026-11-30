-- fam-13: How did Memorial Day weekend compare to last year?

WITH w AS (
  SELECT sum(gross_sales_cents) FILTER (WHERE (created_at AT TIME ZONE 'America/Chicago')::date BETWEEN '2026-05-23' AND '2026-05-25') AS this_year,
         sum(gross_sales_cents) FILTER (WHERE (created_at AT TIME ZONE 'America/Chicago')::date BETWEEN '2025-05-24' AND '2025-05-26') AS last_year
  FROM orders
  WHERE state = 'completed'
)
SELECT round(100.0 * (this_year - last_year) / last_year, 1) FROM w
