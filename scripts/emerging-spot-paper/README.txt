Emerging spot paper portfolio — synthetic fixture only

Run from the repository root:
  node scripts/emerging-spot-paper/run.mjs scripts/emerging-spot-paper/fixture.json > /tmp/emerging-paper-report.json
  node --test test/emerging-spot-paper.test.js

The JSON output contains an append-ordered decision/fill/observation journal,
account summaries, matched closed exits and maturity. Save the output to retain
the journal. Replaying a complete chronological fixture is deterministic; it is
not a persistent live service. No network, order execution, keys or provider
adapter exists. The schema is a provisional coordination fixture, NOT the #1875
feed contract. Real ingestion remains disabled until that feed and its
point-in-time identity, timestamp, quote and first-signal semantics are jointly
validated. The source label is not proof of data provenance.

Contract: events have strictly increasing UTC epoch milliseconds; signals carry
canonical asset and market IDs, firstSignalAt equal to event time, rank 1–1000,
and cohort recent_issue or older_breakout. These labels must be independently
established by the discovery feed; the engine does not infer listing dates.
The signal and quote are assumed jointly observable at the event time, with no
modeled execution delay. A market ID may map to only one asset in a replay,
avoiding duplicate use of its quoted depth within one arm.
Every signal is consumed only once even if rejected. Quotes are event-time
observations with USD bid/ask and available base-asset bidSize/askSize. Null
denotes missing data; status is active, illiquid or delisted. No ranked-universe
membership filter is applied to held assets. Submit observations for held
markets regardless of subsequent rank. All input is known only at event time;
no historical winner selection or late entry is performed.

Prespecified experiment: each policy starts with $1,000 cash, buys $100 total
including costs per eligible signal, and has a $500 entry-cost exposure cap.
An entry occurs only if ALL four arms have sufficient cash/capacity and the
same contemporaneous bid and ask have full-size depth. The 7/30/90-day arms
sell at the first full-size active bid at or after their entry-relative calendar
deadline. Trend exits after at least 7 days at the first observed full-size bid
at least 20% below the highest observed full-size bid since entry. Quotes are
sampled, not continuous; missing intervals are never inferred. Sells are
unlevered, never partial. The synthetic fixture assumes a fee of 10 bp (0.1%)
and adverse impact of 10 bp (0.1%) per side, in addition to the quoted bid/ask
spread. These are not provider or venue costs, and input bid/ask values are
gross prices, not venue-net quotes. The report's costAssumptions states this
model and both rates. Gross equity uses raw bid/ask without fees or impact;
net equity includes all modeled costs.
Amounts use floating-point arithmetic and report rounded USD, not exchange
settlement precision.

Cash remains $1,000. The BTC benchmark buys once at the first event using the
same costs and full-size BTC-USD ask, otherwise it is unavailable; it never
backfills a missing initial quote. Both portfolio and benchmark marks use
full-size liquidation bids and estimated exit costs. Last observed marks are
usable for at most 24 hours; explicit missing bids, delistings or insufficient
depth invalidate a mark immediately. Gaps make equity/return unavailable and
drawdown incomplete; sampled drawdown is not an intraday maximum. Journal
observation issues and holdings show these failures. A recent cached bid is
an indicative mark, identified by valuationType and lastBidAt, never an
executable quote. At or after a fixed holding deadline, a missing or unusable
current bid creates a pending exit with its dueAt and reason; repeated
observations update it. pendingExits in each arm shows unresolved exits, even
when an indicative mark remains available. Its reason is the latest observed
failure; the initial pending_exit journal record preserves the first reason.
The journal records observations,
pending_exit, pending_exit_update and pending_exit_resolved with the actual
fresh full-size fill and resolvedAt; the resolution's reason is the last
failure before that fill. A deadline between observations is first
reported on the next event, with its original dueAt; no events are invented.
Trend exits require an observable full-size bid to trigger and cannot be
inferred from a missing or partial bid. Closed-only winner
concentration is positive winner PnL divided by all positive closed PnL; net
excluding the best requires at least two closes. Entry-relative maturity is
elapsed time, not evidence that an exit filled; comparisons include only
jointly closed pairs and report signed trend-minus-fixed time.

The supplied two-day fictional fixture intentionally has zero matured entries
at 7, 30 and 90 days. Its results are demonstration data, not an actual
coverage report, strategy performance, or evidence of live readiness.
