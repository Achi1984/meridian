# Maker V3 – traded-volume paper arm

V3 is derived from the exact V2 sizing/exit logic on the same recorded ticks.
It has an independent 1,000 USDT simulated account. No exchange/account API is called.
The running V1 and V2 processes need not be redeployed or restarted.

- Gate at the completed signal: the last 60 seconds must have at least 50% of
  the median of the four preceding disjoint 60-second blocks. No normal volume
  or a missing/non-contiguous history means no new entry.
- At submission, recheck the relative gate and require the prior 10 seconds'
  notional turnover to be at least ten times the V3 planned order notional.
  Repeat on unfilled resting limits; never cancel a recorded fill retrospectively.
- Flow is executed buy+sell in base units, converted approximately to USDT using
  the contemporaneous best bid/ask midpoint. Not order-book depth. Missing trades
  in an otherwise accepted feed may still exist.
- Existing positions retain all V2 stop, target, time, depth and funding rules.
- Follow the same V1 order opportunities and fills; V3 cannot add an independent
  entry. Counts distinguish blocked orders, counterpart fills and closed trades.
  Report realized PnL and open positions separately. Costs are already in PnL.
- Historical section up to historicalThrough is a retrospective replay. Later
  committed ticks are forward paper. Do not equate replay with live orders.

## Verification and run

Run from the scalper source at commit 09702fe or equivalent:

    python -B -m unittest test_maker_volume test_maker_depth

A source ledger is opened in SQLite read-only mode with query_only. Use a
separate writable status directory (never the ledger file itself):

    python -B maker_volume.py /data/scalper-v1/ledger.sqlite 1797758734 /data/scalper-v1/maker-volume-v3/status.json

The follower sleeps between bounded reads, runs at lower priority and updates
status atomically. Do not run multiple followers against the same status path.
It is an isolated study process, not a supervised deployment. If the container
restarts, it must be relaunched while the original start tick is still retained;
never silently start a new account. Stop it by terminating only its own PID.

## Read-only attribution

Run `python -B volume_attribution.py /data/scalper-v1/maker-volume-v3/worker.log`
against a complete single-worker log. This reports USDT after costs for blocked
orders that actually filled and closed in V2. The signal timestamp separates
replay from forward observations. Repeated summaries count once. Missing cases,
changed replay boundaries and inconsistent totals invalidate the comparison.
The cut-off is the worker's own historicalThrough value. Check asof and
tapeLagSeconds before interpreting a snapshot. This tool neither starts nor
modifies a paper account.
