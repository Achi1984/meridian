# BTC/ETH Relative Mean-Reversion V1 — Frozen Offline Protocol

Protocol frozen: **2026-12-01 UTC**, before any new replay result. Research-only; no collection, venue orders, runtime, dashboard, or scheduling changes.

## Frozen evaluation

- Completed BTC-USDT and ETH-USDT linear perpetual 4h UTC candles.
- Signal evaluation window: `2020-01-01T00:00:00Z` through (exclusive) `2026-12-01T00:00:00Z`.
- Excluded from all signal entries, control entries, and exposure:
  - `[2026-10-20T00:00:00Z, 2026-11-03T00:00:00Z)`
  - `[2026-11-03T00:00:00Z, 2026-11-17T00:00:00Z)`
- Candle rows are keyed by UTC 4h open time and must be completed and synchronized. Gaps reset signal history; no forward filling.
- At each completed decision candle, `z = (log(BTC close / ETH close) - median(prior 120 log-ratios)) / population_stddev(prior 120 log-ratios)`. The decision candle is excluded from both statistics. Zero dispersion is skipped.
- Both current completed quote volumes must be strictly greater than their own prior-180-bar medians. A signal is only a fresh crossing from `abs(z) <= 2` to `abs(z) > 2`.
- Positive z shorts BTC and longs ETH; negative z longs BTC and shorts ETH. The first synchronized next 4h open is the entry observation, with 100 USDT notional per leg. Only one pair may be open.
- After entry, a completed observation with `abs(z) < 0.5` exits at the following synchronized open. Otherwise exit at the first open after the completed 24-hour observation. A gap without an exit observation censors the trade; the next valid signal must be a fresh crossing.

## Fill, funding, and control conventions

- The candle open is a proxy reference, not an observed quote. Exact-time bid/ask inputs, when present for a fill, replace the proxy spread; missing quotes are explicitly counted and use a fixed adverse 1 bp half-spread per fill. Neither case is described as executable order-book evidence.
- Every one of four fills incurs assumed 5 bp fees and 1 bp base adverse impact. Stress uses **20 bp total adverse impact per fill**, replacing (not adding to) the 1 bp base impact. Spread, fees, and funding remain separate and are each applied once. Stress PnL is reconciled from signed cashflows at all four stressed fill prices using quantities fixed from base entry fills; stress fees use stressed fill notionals. Fee schedules and realized execution costs are not observed and must not be reported as observed evidence.
- Funding is signed at official settlement records strictly after entry through exit: positive rates debit longs and credit shorts, using the record's mark price. Net PnL is unavailable unless both assets' declared official coverage spans the entire trade. Missing funding is not treated as zero.
- One hundred fixed-seed control draws (`20261201`) sample eligible non-signal entry times. Each draw matches calendar-month block, UTC hour, direction, liquidity stratum (minimum leg quote-volume/prior-median ratio `<2` or `>=2`), fixed notional, and the signal duration distribution exactly within each matched stratum. Entries are unique and exposure cannot overlap inside a draw. Failed matches are listed; matching rules are never relaxed.
- Compare signal and control net-PnL distributions and cumulative-PnL drawdown for base and stress costs, including paired signal-minus-control distributions and drawdown deltas per draw. A comparison is eligible only with at least 100 distinct completed signal entries with complete modeled-cost and funding evidence, at least 100 complete matched controls in every draw, and at least two calendar-month blocks. Otherwise status is inconclusive.

## Local input contract

Run `python scripts/research/run_btc_eth_relative_mean_reversion_v1.py [input.json]`. The default local path is `/tmp/meridian-btc-eth-relative-mean-reversion-v1/input.json`; the script performs no fetching. JSON fields:

```json
{
  "candles": {
    "BTC-USDT": [{"openTime": 0, "open": 100, "close": 100, "quoteVolume": 1000, "closed": true}],
    "ETH-USDT": [{"openTime": 0, "open": 100, "close": 100, "quoteVolume": 1000, "closed": true}]
  },
  "funding": {
    "BTC-USDT": [{"time": 0, "rate": 0.0001, "markPrice": 100}],
    "ETH-USDT": [{"time": 0, "rate": 0.0001, "markPrice": 100}]
  },
  "fundingCoverage": {
    "BTC-USDT": {"complete": true, "source": "official source and archive manifest", "start": 0, "end": 0},
    "ETH-USDT": {"complete": true, "source": "official source and archive manifest", "start": 0, "end": 0}
  },
  "quotes": {
    "BTC-USDT": [{"time": 0, "bid": 99.99, "ask": 100.01}],
    "ETH-USDT": [{"time": 0, "bid": 99.99, "ask": 100.01}]
  }
}
```

`quotes` is optional and only exact fill-time quotes are used. Funding coverage metadata must attest completeness against the official settlement source; an empty but attested settlement list means no settlement occurred in coverage, while absent metadata is missing evidence.

## Input availability at freeze

No local candle/funding input bundle is present in the repository or at the default path. No new PnL result is recorded. Required missing bundle fields are `candles.BTC-USDT`, `candles.ETH-USDT`, `funding.BTC-USDT`, `funding.ETH-USDT`, `fundingCoverage.BTC-USDT`, and `fundingCoverage.ETH-USDT`. Exact-time quote snapshots are also absent; these remain explicitly modeled proxy fills, not zero spread or observed quotes.
