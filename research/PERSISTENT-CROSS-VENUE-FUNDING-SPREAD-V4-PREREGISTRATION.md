# Persistent Cross-Venue Funding Spread V4 — Preregistration

Status: **FROZEN BEFORE ANY V4 RESULT**  
Execution impact: **false**  
Auto-promotion: **false**  
Parents: `CROSS-VENUE-FUNDING-SPREAD-V1/V2`, `ADAPTIVE-CROSS-VENUE-FUNDING-SPREAD-V3`

## Why a successor, and what it may not do

V1–V3 are immutable. What they showed, without any rescue:

| Version | Funding PnL | Modeled costs | Net | Gate |
|---|---:|---:|---:|---|
| V1 discovery (BTC/ETH/SOL) | +$7,073 | $3,360 | +6.30% | PASS |
| V1 transfer holdout (DOGE/XRP/LINK/AVAX) | +$9,032 | $4,480 | +5.55% | FAIL (XRP net < 0) |
| V2 (7 assets) | +$4,793 | $5,152 | −0.24% | FAIL |
| V3 adaptive (8 assets) | +$3,113 | $1,120 | +1.24% | FAIL (reverse direction not exercised) |

Two observations motivate V4. They are design inputs, so **every V4 test below uses only assets that no prior version touched**:

1. **Costs, not funding, decided V1/V2.** V1/V2 closed and reopened both legs every month (4 fills, 32 bps per asset-month). That is an accounting choice, not a property of the mechanism. A position that is held pays entry and exit once.
2. **The reverse direction is practically absent.** V3 occupied LONG Binance / SHORT Hyperliquid in 34 of 35 active cycles. V3's own decision allows a fixed-direction successor on untouched data.

V4 therefore tests one new hypothesis:

> A fixed-direction position, LONG Binance USD-M / SHORT Hyperliquid, opened only when the previous month's realized funding differential clearly exceeds stressed round-trip costs, and **held across months** until that differential turns non-positive, earns positive net funding after all costs on an untouched asset universe.

Not allowed: reusing any asset from V1–V3, tuning the threshold, choosing the asset list after looking at PnL, or loosening any gate after a result.

## Universe (rule frozen, names resolved before PnL)

Excluded, because they were used or qualified in V1–V3:
BTC, ETH, SOL, DOGE, XRP, LINK, AVAX, BNB, ADA, DOT, LTC, BCH, TRX, ETC, XLM, HBAR, SUI, NEAR, FIL, UNI, AAVE, ATOM, ARB.

Selection, computed only from data up to 2024-08-31 23:59 UTC:
1. Candidates are assets with a Binance USD-M USDT perpetual **and** a Hyperliquid perpetual, both with public funding and 8h mark history covering all of 2024-08.
2. Rank the candidates by Binance USD-M quote volume in 2024-08.
3. Take the **top 8** that pass the data gate below for 2024-08. The resolver script writes the names, ranks and source hashes to `persistent-cross-venue-funding-spread-v4-universe.json` and commits them **before** the first PnL run.
4. No later replacement. An asset that loses data coverage later fails closed for those months. It is not removed.

## Interval

- Historical stage A: decisions from 2024-10-01 to 2026-12-01 UTC. September 2024 serves only as the first signal month.
- Prospective stage B: decisions from 2027-01-01 to 2027-07-01 UTC, Meridian paper only.

## Signal and position

At each month start M, for each asset:

- `D(M-1)` = sum of realized Hyperliquid funding rates in M-1 minus sum of realized Binance funding rates in M-1. Positive D means the short-Hyperliquid / long-Binance pair earns funding.
- `ENTRY_THRESHOLD = 0.52% × 1.50 = 0.78%`. This is the stressed round-trip cost times 1.5, the same cost-derived formula as V3. It was not chosen from V3 PnL and is not tuned here.
- **Flat → open** when `D(M-1) ≥ 0.78%`, at the first valid 8h mark of M.
- **Open → hold** while `D(M-1) > 0`.
- **Open → close** at the first valid 8h mark of M when `D(M-1) ≤ 0`, or when data for the asset fails closed. The close is costed like any exit.
- Size: $10,000 notional per leg at entry, fixed base quantity, no rebalancing, $20,000 reserved capital per asset slot (1x per leg).
- No stop, no intramonth timing, no reverse direction, no leverage credit, no collateral yield.

## PnL and costs (unchanged from V1)

- Funding: Hyperliquid short = +qty × Σ(rate × mark) per settlement, Binance long = −qty × Σ(rate × mark). Unlike V1, this uses real marks instead of fixed $10,000, because the position spans several months.
- Basis: long Binance (exit − entry) plus short Hyperliquid (entry − exit) per fixed quantity.
- Costs per fill: 5 bps fee + 3 bps slippage, 4 fills per round trip, **charged only on actual opens and closes**.
- Stress: +5 bps per fill.
- An open position at the end of a stage is closed at the last valid mark and charged exit costs.
- Monthly equity is marked to market, including accrued funding and basis, to measure drawdown.

## Data gate (unchanged from V1, per asset-month)

- Binance funding observations ≥ 60, Hyperliquid ≥ 500
- Max funding gap: Binance ≤ 12 h, Hyperliquid ≤ 2 h
- Max 8h mark gap ≤ 16 h, boundary marks within 16 h
- No synthetic reconstruction, fail closed
- Binance data from `data.binance.vision` archives. The live Binance API returns HTTP 451 to GitHub runners.

## Stage A acceptance gate (all must pass)

- ≥ 40 active asset-months in total, and ≥ 5 assets that were active at least once
- Aggregate net return > 0 and Profit Factor ≥ 1.15 over closed round trips **plus** the forced close at the end of the stage
- Aggregate net > 0 at +5 bps/fill stress
- Funding PnL / modeled costs ≥ 2.0
- Max drawdown of marked equity ≤ 5%
- ≥ 4 of 5 chronological windows positive (equal month counts)
- ≥ 75% of active assets net positive, and no asset contributes > 50% of positive PnL

The V1 rule that every asset must be net positive is replaced, **before any V4 result**, by the 75% breadth rule plus the concentration cap. Reason: with 8 independent assets and noisy monthly funding, requiring all of them to be positive mostly tests luck in the weakest asset rather than the mechanism. The concentration cap is tighter than V1's (50% instead of 60%), so a broad result is still required. This change is disclosed here as a deliberate choice informed by V1's XRP failure, and it applies only to the untouched V4 universe.

Decision ladder:
- FAIL → `V4_FAIL_RESEARCH_STOP`. No V5 rescue of this mechanism without new external evidence.
- PASS → `V4_PASS_PROSPECTIVE_PAPER_ONLY`. Stage B runs unchanged.

## Stage B — prospective paper (after a stage A pass)

- Same universe, rules and costs, decisions on real future data only, 2027-01 to 2027-06
- Meridian paper ledger, published on `paper-dashboard-data`, with no orders on any venue
- Pass: net > 0 at stress costs, and the funding/cost ratio stays ≥ 1.5

Even a stage B pass does **not** authorize live trading. Opening real Hyperliquid and Binance positions needs Christoph's explicit approval, accounts, and a separate execution and liquidation risk review.

## Reporting

Per asset and in aggregate: active months, round trips, funding PnL, basis PnL, costs, net, stressed net, funding/cost ratio, max drawdown of marked equity, window results, and failed-closed months with their reasons. Measured and modeled values are kept separate.

## External reference

Lau (2026), *The Funding Carry and a Cross-Venue Spread on Perpetual Futures*, SSRN 6993978, the same reference as V1.

Research only. No order functions, no credentials.

## Amendment 1 — 2026-12-13, before any V4 PnL

The first universe run (workflow 49114117943) rejected **every** candidate for 2024-08 with `HYPERLIQUID_FUNDING_GAP`. The cause is a single missing Hyperliquid funding print that hits all coins at the same hour. Because the timestamps carry millisecond jitter, that gap measures 2.00002 h, and the frozen limit is ≤ 2 h.

Change: Hyperliquid settlement timestamps are aligned to the full hour before the gap check, so the gap counts as exactly 2.0 h. The same alignment is used for every stage A month. Rates, thresholds and limits stay unchanged.

Effect on selection: this affects all 105 ranked candidates identically. No PnL, no funding differential and no result were looked at. The step only judges data completeness.
