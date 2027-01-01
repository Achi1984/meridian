# Closed-Candle Confluence v1 — isolated research, issue #3135

## Decision (29 Dec 2026)

The framexin post describes closed 15-minute candle JSON, a 0–100 model score,
BOS, and staged exits across BTC, ETH, SOL, LINK, AVAX and SUI. Its
100-to-3,850 USD demonstration is not independently substantiated: no complete
timestamped trade ledger, leverage/risk, costs, selection methodology or
out-of-sample sample is supplied. The implied geometric return is about 44%
per trade. Ten trades cannot establish sustainable profitability, and an
entry-price stop is not a guaranteed net breakeven (costs and slippage).

Upstream [PineTS](https://github.com/LuxAlgo/PineTS) documents a separately
developed Pine runtime, OHLCV data sources, programmatic plot results and
streaming. Native Pine support is described as experimental. Its
[license](https://github.com/LuxAlgo/PineTS/blob/main/LICENSE-COMMERCIAL.md)
offers AGPL-3.0 or a commercial license. No upstream dependency, code,
indicator script or package is imported; any eventual integration needs a
license/security/compatibility assessment, not an assumption of free
closed-source distribution. PineTS is an interpreter, not evidence of an edge
or an order execution system. Untrusted Pine scripts must not be executed
in Meridian. No automated AI/model calls are added.

## Existing work and useful delta

- Meridian already has a confluence UI engine (app.js, app-v5.1.8.js).
- Trend-breakout research already excludes the current bar from prior-range
  channels (research/paper-profit-regime-trend-breakout-v1-evaluator.js).
- Existing exits are covered by docs/btc-daytrader-exit-replay.md and
  scripts/research/btc_long_breakeven.py; open PRs #3118, #3121, #3122 and #3057
  address related exits, delay and failed breakouts. Do not duplicate them.
- Useful delta: explicit point-in-time contract, uniform feature packet and
  explainable, deliberately simple deterministic control for later comparison.

## Synthetic reference only

Per-symbol/per-venue contiguous 15m candles; end is exclusive UTC boundary;
final flag and availability of the exact version are explicit. Reject mixed
series, missing/duplicate/out-of-order bars, incomplete history, open/future
or stale candles, malformed fields and 2027 timestamps. A caller-supplied
synthetic label does not authenticate data; the caller must keep this offline
and cannot use it to bypass the rolling-holdout contract.

History begins at UTC midnight, at least 250 bars; EMA starts with SMA seed.
UTC session VWAP approximates VWAP with HLC3 and base volume, not actual trade
VWAP. RVOL uses prior 20 bars only. BOS proxy compares close strictly against
prior 20 highs/lows; no unconfirmed pivot or future bar. Candle fractions
use high-low range, with flat/zero volume/missing features yielding SKIP.

Five equally weighted binary factors per direction (20 points each):
directional body >=50%, RVOL >=1.5, EMA9/21/50 order, close versus session
VWAP, and causal range break. A range break is also mandatory to emit the
research label. Nominal 70 threshold means at least 80 in this discrete
baseline. These are engineering choices, not recovered source rules or
optimal settings. Scores are not probabilities; indicators may be correlated.
No risk sizes, prices, recommendations, position management, models, market
access, or order output. All packets explicitly set execution_authorized=false.

Test locally:
```sh
cd research/closed-candle-confluence-v1
python3 -m unittest -v
```
16 synthetic tests pass locally including mirrored long/short, JSON validity,
exact-time availability, future rejection, stale/gap/duplicate, UTC rollover,
prior range equality and malformed input. Independent internal method/code
review found a huge-integer validation error; fixed and regression-tested.
No historical profitability, feed authenticity, live latency, Pine parity or
independent out-of-sample result is demonstrated.

## Next stages (proposals only; not a registered or authorized run)

1. Establish point-in-time, source-pinned historical OHLCV and execution
   coverage, time/venue normalization and data completeness separately.
   Preserve exact original receipt/version; do not reconstruct missing data.
2. Before results, register the fixed baseline vs plain range-break and
   predeclared one-factor ablations; compare same entries/risks where
   applicable, no threshold search. Separate 2021–2023 and 2024–2026,
   long/short, regimes, venues and missing coverage. Include all signals,
   transparent skipped reasons, net R, drawdown, turnover and trade count;
   base and doubled costs, without best five trades/weeks, matched capital and
   correlated exposure. Reject insufficient sample or unreplicated edge.
3. Reuse existing exit-replay and order-book evidence (no new exit bot).
   Entry only after actual availability + latency using executable next quote;
   account for slippage, spread, fees/funding and gap/intrabar stop ambiguity.
   Test gross entry stop vs cost-aware break-even as separate arms only if
   not already claimed by existing PRs.
4. Only after a deterministic baseline is validated, compare an optional
   frozen model/prompt/version and logged outputs with the baseline on the
   same information set. At 6 pairs x 96 closes/day, individual scoring
   implies 576 opportunities/day (17,280 over 30 days), whereas one batch at
   each close implies 96 per day. Measure incremental net value, inference
   latency, failure modes, repeatability and full costs; no paid calls here.
5. For future independent 2027 evaluation, comply with
   research/rolling-2027/README.md including scope review, release receipts,
   preregistration before the future window, separate evaluator and no
   protected-data access. This draft does not register a candidate, unlock a
   scope, authorize a backtest or permit deployment.

No changes to STATUS decisions, frozen M19.183, existing bots, accounts,
deployments, mobile/dashboard, permissions or funding. No actual 2027 data.
