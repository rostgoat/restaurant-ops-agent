-- fam-10: Did the Lunch 20 promo bring in more orders or just cheaper ones?

WITH lunch AS (
  SELECT created_at AT TIME ZONE 'America/Chicago' AS local_time
  FROM orders
  WHERE state = 'completed'
    AND channel IN ('in_store', 'square_online')
)
SELECT count(*) FILTER (WHERE local_time::date BETWEEN '2026-08-03' AND '2026-08-30')
     - count(*) FILTER (WHERE local_time::date BETWEEN '2025-08-03' AND '2025-08-30')
FROM lunch
WHERE extract(hour FROM local_time) BETWEEN 11 AND 13
