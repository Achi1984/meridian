-- Private independent read. At 12 minutes past a slot the observer is overdue.
WITH expected AS (
 SELECT floor((extract(epoch from now())*1000-720000)/900000)::bigint*900000 AS slot
 WHERE now() < timestamptz '2026-12-31 23:00:00+00'
)
SELECT to_timestamp(e.slot/1000) AS expected_boundary,
       coalesce(o.status,'missing_observer') AS observation,
       CASE WHEN o.sample ? 'analysis_error' THEN 'rejected'
            WHEN o.sample ? 'analysis' THEN 'available' ELSE 'unavailable' END AS analysis,
       p.checked_at, now()-p.checked_at > interval '20 minutes' AS writer_stale
FROM expected e JOIN public.algo_paper p ON p.id=1
LEFT JOIN public.algo_observations o ON o.slot=e.slot
WHERE e.slot>=1798315200000;
