# Meridian Research MR03.1–06

Read-only hourly research. The workflow consumes mr-events from main and optionally
the public market context from v12-market126. It only writes its own artifact.
No bot, signal gate, exchange key, account or order dependency.

Run tests with `python3 -m unittest discover -s scripts/mr_observe -v`.
To capture locally, extract the main mr-events artifact into input/, put the
run number in input/run, and optionally copy prior state.json to previous/.
Run `python3 scripts/mr_observe/observe.py` with Python 3.11+. Store out/
separately. A PR has a fresh history. Only main carries the state across runs.

## Interpreting the artifact

* calendar.json combines TokenUnlocks and [DefiLlama](https://defillama.com/unlocks)
  scheduled cliffs. Coverage counts use unique CoinGecko IDs and UTC days.
  Multiple sources may disagree. Never add amounts across sources. A forecast
  does not establish an actual transfer, sale or the exact execution time.
* samples.json holds retrospective dates by provider ID. Historical cliff schedules
  are reconstructed today and may have changed. The supply group uses reported
  circulation changes of at least +1% from MR01. These groups can overlap.
  Results are descriptive and subject to current coverage and survivor bias.
* state.json freezes the first visible scheduled date per ID and day when the
  remaining time is over seven and at most eight days before UTC midnight.
  Keep cancellations and subsequent revisions in that original cohort.
  Separate forward results require both completed windows. The rolling evaluation
  includes event days 60 through 9 days ago. Earliest first per asset and group,
  at least 15 days apart within that window. No inference across overlapping assets.
* comparison.json and market.json contain matched calculations and OKX inputs.
  Use UTC daily opens from closed bars, from D−7 to D and D+1 to D+8. Skip D.
  Hypothetical 100 USDT entry per side. Fees 5 bp and slippage 3 bp per side
  applied to entry and exit value, doubled under stress. Use realized rates
  on constant 100 USDT reference notional after start through end, positive
  paid by longs. This approximates funding without intraday mark-price changes.
  Drop both windows if a day or settlement is missing or cadence changes.
  Aggregate means are per event, not cumulative or compounded PnL.
* attention.json uses Stocktwits crypto channels. Count distinct authors after
  removing reshares and repeated text. The 30-message API page may truncate
  activity. A spike needs at least five authors and three times the median
  of six or more uncapped observations in the preceding 24 hours.
  No raw posts or user IDs are stored. No X coverage is assumed.
* MR05 uses Ethereum finalized ERC-20 Transfer logs for USDT and USDC at
  [Binance 14](https://etherscan.io/address/0x28c6c06298d514db089934071355e5743bf21d60).
  Count each transaction hash and log index once. Initial window 300 blocks,
  maximum recovery 600. Gaps are explicit. The 100,000-unit flag measures size.
  Internal transfers are possible. This is a sample of one labeled wallet.
* sector.json ranks fixed baskets with at least three markets by seven-day
  median return less BTC return in percentage points. Daily opens through
  yesterday UTC. A price comparison alone cannot establish capital flows.
  errors.json records missing endpoints. Missing measurements are unknown.

controls.json adds a descriptive BTC short comparison on the same UTC dates
and identical costs. No beta or sector adjustment. A page-limited current
stream has unknown spike status. Reference windows may not overlap and at
least 80% of sampled windows must be uncapped. If the previous main artifact
expires, a reset is recorded. A stale Ethereum tip (>30 min) or a stationary
cursor triggers the alternate public node. No estimate is made for missing blocks.
