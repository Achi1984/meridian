# OKX Fib paper/demo closed-trade reconciliation

**Evidence cut:** `2026-12-01T21:01:02.608Z`
**Instrument:** `BTC-USD_UM_XPERP-310328`
**Source:** public [`fib-demo.json`](https://github.com/Achi1984/meridian/blob/paper-dashboard-data/fib-demo.json), Git blob `ebc47709ee01d41cfd8129ddeebe13d1c2246ff7`; SHA-256 of the full downloaded source: `fc9176df7bcc7fbb290f22e0d8fbcebec27026aefa55f3e9d95572dbe03890be`. The adjacent JSON is a pinned excerpt of every closed paper/demo row and relevant valuation/venue fields.

Reproduce the comparison with:

```sh
node scripts/research/compare-okx-fib-report.mjs research/evidence/okx-fib-demo-2026-12-01.json
```

The comparison uses the existing `matchFibDemo()` helper ([`v11/okx-demo-report.js:13-16`](../../v11/okx-demo-report.js)) and exact `(frame, bar, side)` identity. Only closed records are eligible; duplicate identities are reported as ambiguous, never paired. The paper-net and fee interpretation follows the model formula at [`scripts/research/okx_fib_demo.py:163-165`](../../scripts/research/okx_fib_demo.py), with `SIZE=0.0001 BTC` at [`scripts/research/okx_demo_round_trip.py:9`](../../scripts/research/okx_demo_round_trip.py) and the model fee rate at [`scripts/research/okx_fib_demo.py:14`](../../scripts/research/okx_fib_demo.py).

## Coverage

| Frame | Closed paper | Closed demo | Unique pairs | Paper-only closed | Demo-only closed |
|---|---:|---:|---:|---:|---:|
| 15m | 3 | 2 | 2 | 1 | 0 |
| 30m | 2 | 1 | 1 | 1 | 0 |
| 1H | 2 | 0 | 0 | 2 | 0 |
| 4H | 1 | 0 | 0 | 1 | 0 |

Paper-only identities are 15m/1796091300000/buy, 30m/1796079600000/buy, 1H/1796004000000/buy, 1H/1796090400000/buy, and 4H/1795867200000/buy. The 30m signal at bar `1796079600000` is not a match for the 15m demo at that bar. There are no unmatched closed demo rows.

## Matched outcomes

The percentage column is net PnL divided by USD entry notional and is **indicative only**. Paper uses the report's `sizeBTC=0.0001`; demo quantity is inferred from gross PnL and entry/exit prices (0.0001 BTC for each pair), not directly reported by the venue. Comparing USD-equivalent paper returns with USDC demo returns assumes `1 USDC ≈ 1 USD`; no FX observation is present.

| Frame / bar (UTC) / side | Paper net (USD-equivalent) | Demo net (USDC) | Paper normalized | Demo normalized |
|---|---:|---:|---:|---:|
| 15m / 2026-11-30 01:15 / sell | -0.048061340 | -0.064990185 | -0.800980% | -1.084851% |
| 15m / 2026-11-30 23:00 / buy | +0.216068930 | -0.012262350 | +3.625318% | -0.205554% |
| 30m / 2026-12-01 02:00 / buy | -0.115399550 | -0.158983915 | -1.912406% | -2.636361% |

### 15m sell — 2026-11-30 01:15 UTC

- Both records have stop `60423.6` and target `58877.3`. Paper's exit price is the stop level, although its explicit `exitReason` is absent. Demo entered at `59907` and exited at `60496.7`; the stored venue exit order and fill time are present.
- The paper entry reference is `60003.2`; its captured quote was bid `59907` / ask `59964`, and the demo fill equals that bid. Relative to the paper reference, the lower short entry is adverse by `96.2 USD/BTC`; the higher demo exit is adverse by `73.1 USD/BTC`. Together they explain the `0.01693` gross-PnL difference at the inferred size.
- Paper model fees are `0.006021340` USD-equivalent using the recorded `0.0005` rate and `0.0001 BTC` size. Demo entry/exit fees total `0.006020185 USDC`; funding is `0`. Fees therefore do not explain the material divergence. The report lacks trigger/configuration and exit-reason evidence, so it does not establish why the demo close was beyond the stop.

### 15m buy — 2026-11-30 23:00 UTC

- Both records have stop `58925.6` and target `61821.4`. Paper's exit equals the target price, but its explicit exit reason is absent. Paper net is `+0.216068930`; demo entered at `59655` and closed at `59592` for `-0.012262350 USDC`.
- The paper entry reference is `59600`; its captured quote was bid `59654.8` / ask `59655`, equal to the demo entry fill. The entry difference is adverse by `55 USD/BTC`; the exit difference is adverse by `2229.4 USD/BTC`. These prices explain a `0.22844` gross-PnL difference at the inferred size. Model fees are `0.006071070` USD-equivalent; demo entry/exit fees total `0.005962350 USDC`; funding is `0`. Fees are too small to explain the outcome reversal.
- The demo close is below its entry but above its configured stop, and below its target. No OKX trigger/configuration record or exit reason is present for this trade. The cause of the close remains unknown; do not infer it from the simultaneous 30m paper result or an unrecorded trigger.

### 30m buy — 2026-12-01 02:00 UTC

- Both records have stop `59248.4` and target `62142.9`. Paper's recorded exit is the stop (`exitReason: stop`); the confirmed demo fill is `58774`, `474.4 USD/BTC` below the stop.
- Demo entered at `60304.3`, equal to the captured paper quote ask `60304.3` and `38.3 USD/BTC` below the paper entry reference `60342.6`. The better demo entry does not offset the adverse exit. The gross difference is `-0.04361` at the inferred size; paper model fees are `0.005979550` USD-equivalent, demo fees total `0.005953915 USDC`, and funding is `0`.
- The venue reports a confirmed exit fill/order, but its trigger snapshot is still `live`, with blank `triggerTime`, `actualPx`, and `actualSide`, and `actualSz: 0`. Configured stop/target trigger types are `last`. If `live` means the algo had not fired, this conflicts with the confirmed close and flat-position check; the snapshot cannot establish whether the trigger state is stale or the exit used another path. The reason for the fill and any trigger/slippage contribution remain unknown.

## Currency, size, and evidence limits

- Prices and notional references are USD-denominated. Demo `grossUSDC`, fees, funding, and net fields explicitly identify USDC. Paper `net` has no currency field; the source calculation multiplies BTC size by USD price changes, so this audit labels it USD-equivalent rather than silently treating it as USDC.
- Direct per-trade venue fill size is absent. The approximate `0.0001 BTC` demo sizes are arithmetic inferences from reported gross PnL and prices, not venue size receipts, so normalized returns are not authoritative size-verified metrics. Paper's `0.0001 BTC` size and `0.0005` fee rate come from the shared valuation/model. The modeled paper fee is `(entry + exit) × size × feeRate`, matching the source's fixed-rate two-fill formula; it is not an exchange fee receipt.
- Paper per-order fee receipts and a paper funding field are absent. Demo funding is explicitly `0` for all three pairs. No trigger cause is established for either 15m demo close or the 30m close.

**Action:** retain entry/exit fill quantities and fee currencies, per-order fill receipts, and terminal protection trigger attribution in future evidence exports. Until those fields exist, keep the 15m/30m close causes unknown. This is an offline audit only; it changes no strategy, sizing, protection, order, or dashboard behavior.
