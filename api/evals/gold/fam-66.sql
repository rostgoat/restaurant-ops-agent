-- fam-66: Are we getting more chargebacks than last year? How do we stop them?

SELECT count(*)
FROM payments p
WHERE p.refunded_amount_cents > 0
  AND p.created_at >= timestamp '2026-01-01' AT TIME ZONE 'America/Chicago'
  AND p.created_at <  '2026-10-24T15:00:00Z'
