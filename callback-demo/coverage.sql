-- Bind :scenario and :cutoff (inclusive minutes). One row per eligible request.
-- Keep the attempt filters in the join so requests without a call remain visible.
SELECT r.request_id,
       COUNT(a.attempt_id) AS attempts,
       MIN(a.attempted_minute) AS first_attempt,
       MIN(CASE WHEN a.acknowledged_minute <= :cutoff
                THEN a.acknowledged_minute END) AS first_ack
FROM requests AS r
LEFT JOIN attempts AS a
       ON a.request_id = r.request_id
      AND a.scenario = :scenario
      AND a.attempted_minute BETWEEN r.requested_minute AND :cutoff
WHERE r.requested_minute <= :cutoff
GROUP BY r.request_id
ORDER BY r.request_id;
