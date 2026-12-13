# Persistent Cross-Venue Funding Spread V4 — Stage A Result

Workflow run: **49114647247** (branch `research/v4-stage-a`, commit f7ed3e4)  
Universe frozen before this run: commit f7ed3e4, resolver run 49114470923  
Protocol SHA-256 (incl. Amendment 1): `dbff8f944ab8…`  
Evidence: `persistent-cross-venue-funding-spread-v4-stage-a-result.json`

## Result (decisions 2024-10 … 2026-11, 8 assets, $160,000 reserved)

| Metric | Value | Gate |
|---|---:|---|
| Net PnL | **+$4,250.64** (+2.66 %) | > 0 ✓ |
| Net at +5 bps/fill stress | +$4,070.64 | > 0 ✓ |
| Funding / basis / costs | +$4,536.91 / +$1.73 / $288 | — |
| Funding ÷ costs | 15.75 | ≥ 2.0 ✓ |
| Round trips | 9, none with a loss | PF ≥ 1.15 ✓ (no losing trip; PF undefined/∞) |
| Max drawdown, marked equity | 0.04 % | ≤ 5 % ✓ |
| Active asset-months | 107 | ≥ 40 ✓ |
| Assets ever active / net positive | 8 / 8 | ≥ 5, ≥ 75 % ✓ |
| Largest share of positive PnL | 26.8 % (TIA) | ≤ 50 % ✓ |
| Positive windows | 5 / 5 | ≥ 4 ✓ |

**Decision: `V4_PASS_PROSPECTIVE_PAPER_ONLY`**

| Asset | Active months | Net | Close reason |
|---|---:|---:|---|
| TIA | 15 | +$1,137.8 | differential ≤ 0 |
| WIF | 20 | +$861.1 | data fail-closed 2026-06 |
| TON | 12 | +$727.6 | data fail-closed 2026-06 (Binance archive missing 2026-07 … 11) |
| WLD | 21 | +$603.9 | data fail-closed 2026-06, reopened, closed at stage end |
| CRV | 14 | +$556.3 | differential ≤ 0 |
| ORDI | 18 | +$238.0 | data fail-closed 2026-06 |
| BOME | 2 | +$92.6 | differential ≤ 0 |
| NOT | 5 | +$33.2 | differential ≤ 0 |

## What this does and does not show

- The holding logic works on an untouched universe: costs are 6 % of funding, basis is almost zero, and every asset is positive.
- **The return is small.** It comes to +2.66 % on reserved capital over 26 months, about 1.2 % a year. Measured on capital that was actually deployed it is higher, but this is not a high-return strategy.
- **The edge is shrinking.** Window PnL fell from +$2,074 to +$1,072, +$726, +$130 and +$248. The later windows contribute little.
- 2026-06 failed the data gate for all 8 assets. The cause is not verified yet, most likely a Hyperliquid data gap. All open positions were closed fail-closed at that point.
- Model limits: no margin, transfer or liquidation costs; Hyperliquid counterparty risk not valued; fills on 8h marks.

## Next allowed step

Stage B prospective paper only (2027-01 … 2027-06), with unchanged rules. In Stage B the decision is taken at the first 8h mark after the official Binance monthly funding archive is published (about 08:10 UTC on the 1st). No live trading without Christoph's explicit approval.
