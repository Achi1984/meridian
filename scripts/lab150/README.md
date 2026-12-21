# V12.146–150 · Isolated paper experiments

[Dashboard](https://github.com/Achi1984/meridian/blob/v12-lab150/Dashboard.md) · [Report](https://github.com/Achi1984/meridian/blob/v12-lab150/report.json) · [Registration](https://github.com/Achi1984/meridian/issues/2220)

Only the dedicated v12-lab150 branch receives output. No exchange credentials,
orders, production bot state or strategy switching. Scheduled hourly at minute
08 UTC. GitHub Actions can deliver later. STOP on the data branch pauses
publication. Every PR runs a non-publishing rehearsal.

## Study design

Use fully closed public OKX USDT swap candles and realized funding, per
scripts/v12/transfer.py. Check the uniform 1/2/4/8 hour funding grid. Start with
30 complete days at an hourly cutoff and at least five additional warmup days.
Freeze inputs, period, selection and launch on the first successful main run.
Compute the first 21 days and next 9 days separately, each starting flat.
The 30-day continuous display is descriptive only. No optimization on the
9-day results and no substitution if the original candidate fails.
These are exploratory samples across multiple related markets.

* V12.146 compares the V12.67 four-hour reversal holding period on ALGO, ICP,
  ENA, ETC and LTC at four thresholds. The high of the last closed bar is
  compared with the open four candles back. Keep the red candle, 0.5% retreat
  and 1.5× prior median volume conditions. Enter at next open, cap at 1,000
  USDT or remaining equity. Model 7 bp all-in per side including slippage.
* V12.147 adapts the threshold to four times the population standard deviation
  of 96 15-minute log returns before the measured hour, bounded to 0.5–2%.
* V12.148 reuses the original BTC Short step, with 1h pullback confirmation,
  closed 4h ranges, ATR trailing, 0.5% compounded or 5 USDT fixed risk,
  no leverage. Include BTC, ETH, SOL and the five reversal markets. Aggregate
  one common 15-minute feed into hourly bars. Assume 5 bp fee plus 3 bp
  adverse execution per side and no exchange lot rounding.
* V12.149 rechecks gaps in completed BTC journal trades separately. Require
  bracketing realized payments, verified hourly opens and agreement with
  payments already booked. Show original and reconstructed amounts without
  changing ledger sizes. Stress here doubles fees only.
* V12.150 ranks eligible rows by development stress net. Require positive
  realized, net and stress results, drawdown below 15% and at least 5 closed
  trades in development and 2 in the separate control. Take one per direction
  at half weight. Cash earns zero. The first complete forward hour begins
  at the next UTC hour after selection, never carry in a historical position.
  Combine the independent strategy returns at half scale without rebalancing.
  Missing selected markets suspend the valuation. No additional fees on the
  virtual combination. The strategy stress tests double trading costs at
  the same quantities. Funding uses settlement bar opens, not account bills.

## Reproduction

Run python3 -m unittest discover -s scripts/lab150 from repository root.
The workflow supplies btc.json (raw and blob_sha), ledger/report.json and
ledger/candles.json.gz when initialized. experiment.py reads those files,
checks immutable candle overlap before appending, and writes under result/.
A failed overlap or broken funding grid excludes the market with a visible
reason. Marked open positions include liquidation costs. All fills are
theoretical and lack executable size guarantees. Scheduled replay can catch
up on missed bars, so forward results measure rules, not order latency.
