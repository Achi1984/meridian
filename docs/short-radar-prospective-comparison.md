# Prospective short-radar comparison

This is a read-only paper study, not a trading system. The existing radar's
universe, signals, alert history and cadence are unchanged. The historical
motivation was 112 paired alerts: retest +11.07 USDT versus immediate -27.88
USDT before funding; retest was -3.41 USDT excluding BLUR and H. These
retrospective figures are **not evidence for the prospective cohort** and are
not included in its results. The study lives in
`shortComparison` in the same `short-radar.json`/`prior.json` state, independently
of the radar's 30-day alert retention; its registration marker and any
`shortComparisonPending` replay queue live alongside it.

## Frozen registration

The enrollment window is **2026-12-04 00:00 UTC inclusive to 2026-12-11 00:00
UTC exclusive**, based on actual detection time, not signal close time. The
registration must be published before the start. The scheduled radar run
registers it in existing state; deployment alone does not. Verify
`shortComparison.status == "registered"`, `registeredAt < protocol.start`,
`publishedAt < protocol.start`, and the identical `shortComparisonRegistration` in the published
`paper-dashboard-data` state before the start. Missing or changed registration,
protocol or marker fails closed, without changing the existing radar; inspect
`shortComparisonError`, `shortComparisonPending` and workflow failures. Missing
initial radar state or an initial run after the start is permanently
unregistered. Never delete or reset the study to restart it: losing both study
and marker cannot be distinguished from an installation that never registered.
A new protocol requires a new separately preregistered study.
`publishedAt` is the GitHub committer time of a previously published radar file
containing the registration, obtained on the next sample. The study will not
run after the start without this pre-start publication evidence. The first
registration publication and the subsequent proof publication are distinct.

Each newly detected alert in the window is retained once by instrument and bar
close, including backfills, overlapping alerts, missing quotes and no-retest
cases. Previously detected alerts are not re-enrolled. The source remains the
existing dynamic top-loss universe plus WLFI; scanner errors, universe errors,
missed quarter-hours and its bounded 24-hour backfill make the population
incomplete and are not zero-signal observations. Coverage records contain scan
errors and gap boundaries. The first regular post-window scan records any
uncovered tail through the end as a gap, including an entirely missed window;
it does not assert that a scan occurred at the end. Scanner selection and
publication failures can also leave unobservable alerts. Alerts first detected
after enrollment are excluded.
Events enrolled before the end continue maturing after it.

## Rules

* Immediate: sell at the first fresh post-detection bid within five minutes.
* Retest: after detection, require a **fully subsequent** confirmed 15-minute
  candle whose high reaches the broken low and whose close is below it, within
  four hours of detection. Enter at a fresh post-confirmation bid within five
  minutes of that candle's close. A missing candle blocks inference across the
  gap; late confirmation is not traded retroactively. Missing data, quote
  failures, no retest and expired windows are visible. Every entry requests a
  new book after its decision (for retests, after the candle response), and
  after all exit processing; the book timestamp must also be post-decision.
  A failed or stale entry book is retried once in the same observation after
  250 ms, provided the five-minute deadline has not passed. Each attempt has
  its own post-decision timestamp requirement; an already expired quote is
  never replayed. Comparison book requests use a two-second socket timeout per
  attempt; the attempt count is bounded, not a hard wall-clock guarantee.
* Hold 15 minutes from the observed entry; exit on the first sampled ask at or
  after the hold, within five minutes of the deadline. A sampled ask at or above
  a 1% adverse move from the impacted entry exits earlier at that ask.
  If the entry book's impacted ask already reaches that stop, the stop is
  triggered immediately but cannot fill at the pre-entry book: request a fresh
  post-entry ask and flatten at that price even if it has recovered. If that
  quote fails, the stop remains pending and capital stays reserved until a
  fresh exit quote or the exit deadline; after the deadline the exit is unknown.
  Pending stops receive the next available exit-only wake.
  Stop observation is **only at sampled quotes**: an intrainterval stop or price gap
  is unknown, and the reported result is not a continuous-stop backtest. A
  missed exit deadline is unknown, not an assumed fill.
* $100 notional per event; 8 bp fee and 2 bp adverse impact on each side.
  Gross includes impact; impact is separately reported and is not subtracted
  twice. Funding is unknown and excluded, not zero. No leverage, margin,
  liquidation, depth or executable-size claim is modeled.
* Independent arm accounts have $300 capital and at most three positions.
  At a sample, existing exits are evaluated first, then entries in
  `(detectedAt, instrument:closedAt)` order. Capacity applies independently
  to each arm; rejected events still appear in the unconstrained event sum.
  Available capital is the initial $300 plus known realized net PnL less the
  $100 reserved and the paid entry fee for each open or unknown account
  position. The next entry's fee must also fit. Thus initially only two
  $100 entries fit once fees are included; losses further reduce capacity,
  while realized gains never relax the three-position limit. Closed PnL
  already includes both fees, so its entry fee is not deducted twice.
  An unknown exit permanently reserves its account slot and notional: no cash
  or exit fill is invented. This is deliberately conservative.

Both arms show event sums and separately feasible account results, fees, impact,
net before funding, UTC exit-day and symbol PnL, and PnL excluding the two
highest net-contribution symbols (ties sorted by symbol). Account return uses
the fixed $300 denominator and only known realized outcomes; unknown and open
positions make it incomplete. Drawdown is explicitly **realized-only**, from
the initial $300 with closed PnL ordered by exit time and event ID; it does not
mark open positions, and is not marked-equity or intratrade drawdown. No
complete account equity or actual performance is asserted.
Each arm also reports total and status/reason counts, quote and coverage
failures, backfills, and event counts by UTC detection day and symbol. The
paired-completed-event summary excludes incomplete pairs and is an event-level
comparison, not a feasible account return.

The regular radar still scans on its existing quarter-hour cadence. Within the
same running job, exit-only wakes are scheduled just after the earliest open
position's hold deadline, retrying unavailable quotes roughly every 15 seconds
until the next regular scan or deadline. These wakes do not scan for alerts or
enter retests. After the fourth scan the job handles already-open exits only
until shortly before the next scheduled job, without starting an extra runner.
This matters for an entry at :03: a :15:15 scan is too early and :30:15 is too
late; the exit wake near :18 obtains a genuine post-hold quote. The five-minute
exit grace is unchanged. API delays, scheduler delays, failed publication,
job overlap or downtime can still miss the window; late or pre-due prices are
never treated as timely, and the outcome remains unknown when the deadline
is missed. Sampled stop coverage remains incomplete between these observations.
The normal scan, its other paper publishers, and publication run serially in
the same job. A scan that starts just before an exit is due can run longer
than the five-minute grace, preventing the exit-only wake from running in time.
There is deliberately no concurrent writer or extra runner: after such a delay
the exit is unknown and account capital stays reserved, not retrospectively
filled. Socket timeouts, retries and many simultaneous alerts can contribute.
Exit-only wakes preserve the pending-alert replay queue and waiting retests
unchanged; the next normal scan processes them. The post-fourth-scan cutoff is
the next hour at :02:45, or earlier if no open exit can be serviced before it.

## Persistence and limitations

Each run reads the last published state, works on a copy, and publishes the
whole report through the existing Contents API on the existing schedule.
The workflow reads raw content at the most recent file commit, checks the Git
blob hash against metadata from that same commit (including for files over
1 MB), compares the current file SHA with the SHA it read and uses that SHA as
a conditional PUT, refusing to overwrite concurrent changes. The local
cursor advances only after a successful PUT. A failed PUT or crash can lose
unpublished quotes and newly observed outcomes: the next run cannot recover
them retrospectively, and may register a gap, late entry or unknown exit. A PUT
that succeeded despite a lost response is picked up by the next run. Do not
manually replay lost quotes or infer fills. Failed study advancement preserves
newly detected candidates in the replay queue while the existing radar keeps
working. A corrupted or missing state cannot be repaired automatically without
risking data loss.

Focused checks: `python -m unittest discover -s scripts/research -p
'test_short_radar_comparison.py'` and `python -m unittest discover -s
scripts/research -p 'test_read_short_radar_state.py'`. Registration and publication must additionally
be verified in the deployed workflow; local tests do not activate the study.
