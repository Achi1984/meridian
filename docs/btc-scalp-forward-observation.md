# BTC scalper forward quote observations

The BTC scalper's existing scheduled-timeout follow-up can observe newly
closed one-minute bars only while a valid, newly admitted entry receipt is
waiting for its ten-minute timeout. For each admitted wait it uses the cached
21-bar lookback, evaluates at most the next seven bar closes, and requests a
book only when a new breakout qualifies. The per-wait request budget is one
lookback, seven bar reads, and four candidate books; the already scheduled
timeout book remains separate and has priority.

Qualifying forward quotes are stored in the separate
`quoteAudit.forwardObservationJournal`, not in the baseline quote observations
used by the existing round-trip comparison. Rows retain the decision time,
bar close, side, exact bid and ask, exchange timestamp (`at`), and local
receipt timestamp (`observedAt`). The journal also retains evaluated, missed,
rejected, quota, overlap, and request counters. Late or unavailable bars and
quotes are recorded as gaps; a later quote is never used to fill a missed
bar's observation.

This adds at most seven intervening bar opportunities for each admitted
timeout wait. It does not create another runner, extend the job deadline,
change replay balances or fills, or imply continuous quote coverage between
scheduled waits. Coverage remains limited to these bounded wait windows and
depends on timely bar and book responses.
