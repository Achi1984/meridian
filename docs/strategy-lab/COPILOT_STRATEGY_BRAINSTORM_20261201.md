# Copilot strategy decision memo — 1 December 2026

**Scope:** analysis only. This memo changes no strategy, workflow, collector,
paper account, deployment, or authorization. Historical numbers below are
measured model results; the recommendation is a hypothesis, not a profit
claim.

## Decision

### Nominate: BTC delta-neutral funding carry (`BTC_FUNDING_CARRY_FILTER_V1`)

**Mechanism.** When the trailing 21-settlement mean funding rate is sufficiently
positive, long spot BTC and short the same BTC quantity in a linear perpetual.
The position earns the carry while the matched legs reduce directional beta.
The mechanism is economically credible only if funding survives both legs'
fees, spread, adverse impact, basis movement, and any unpaired-fill interval.

This is a paper hypothesis, not a new live strategy. It is intentionally
different from the already-tested multi-asset cross-venue spread families:
it is one BTC pair, same-quantity delta neutral, and uses a settlement-average
filter rather than a venue-spread direction rule.

**Existing measured evidence (not validation).** The pinned report
[`research/BTC-FUNDING-CARRY.md`](../../research/BTC-FUNDING-CARRY.md) reports
the fixed filter at **+8.89 USDT** in 2025 and **+2.90 USDT** in 2026, still
**+5.59** and **+1.21** at double modeled costs. The report also records
important omissions (intraday liquidation, lot rounding in the original
replay, exchange failure, and unpaired fills), so these figures do not
demonstrate future profitability.

## Frozen paper protocol

| Item | Predeclared rule |
| --- | --- |
| Observable inputs | Confirmed BTC spot/perpetual prices, the official settlement timestamps, and the last 21 completed funding settlements. No current or future settlement may enter the signal. Missing, stale, duplicated, or unexpected-schedule data rejects the decision. |
| Entry | At the first eligible hourly observation after a settlement, enter only when the 21-settlement arithmetic mean is `>= 0.008%` per settlement and both legs have an executable quote. Buy spot and short the same BTC amount. No leverage multiplier, averaging, or discretionary direction. |
| Exit | Close both legs when the latest 21-settlement mean is `<= 0`, at the first valid post-settlement decision; also close at the end of the window. An unpaired leg or missing close quote is `UNRESOLVED`, not a zero-price exit. |
| Size | Start with 1,000 USDT paper equity; each leg's initial notional is at most 40% of equity. Use the already fixed OKX increment of `0.0001 BTC`, round down to the common executable amount, and skip below the paired minimum. Do not resize after observing results. |
| Costs | Charge spot fee **10 bp** and perpetual fee **5 bp** per fill as conservative placeholders until venue/account schedules are independently verified; otherwise reject the run. Model **3 bp adverse spread/impact per leg per fill**, separately from fees, and publish the observed quote spread and modeled impact. Funding is the signed official settlement cashflow on the short leg only while both legs are paired; no funding is imputed during an unpaired interval. |
| Benchmark | Compare the same window and starting equity against (a) zero-cash and (b) BTC spot buy-and-hold, with identical valuation timestamps. Report net PnL, return, drawdown, turnover, fees, spread, impact, funding, basis, unpaired time, and unresolved marks. |
| Forward window | Frozen UTC window: **2026-11-29 16:00 through 2026-12-29 16:00**, inclusive of settlements. The window is not extended, moved, or relabeled if activity is low. |
| Minimum sample | At least **10 completed paired entries** and **20 active settlement intervals**. Fewer is `INSUFFICIENT_ACTIVITY`, not a pass and not a reason to lower the threshold. |
| Loss limits | Pause new entries at a 2% one-day net-equity loss or 10% drawdown from the lifetime high-water mark, whichever occurs first. Preserve the pause; do not auto-restart or force-close solely because a limit was reached. These are paper risk controls, not guaranteed maximum losses. |
| Rejection | Reject the hypothesis if net return is not positive after all costs, stress costs, and unresolved/unpaired accounting; if it does not beat zero-cash; or if either benchmark comparison and the minimum sample cannot be reported. A positive result with incomplete execution evidence is also rejected as evidence. |

The paper must retain raw quotes, settlement receipts, signal timestamps,
paired fills, marks, fees, funding, basis, gaps, and an append-only ledger.
Historical replay is diagnostic only; the forward result must be frozen before
reading outcomes. No result authorizes Paper deployment or live trading.

## Deprioritize: BTC directional/grid variants

Stop spending research budget on parameter tweaks to the BTC grid/directional
family. The pinned dynamic-grid report
[`research/DYNAMIC-GRID-PROXY-V1-RESULT.md`](../../research/DYNAMIC-GRID-PROXY-V1-RESULT.md)
measured **-8.07%** net return, **-18.50%** under stress, and **32.97%**
maximum drawdown for its best predeclared candidate; both tested intrabar path
modes remained negative. That is stronger evidence against the family than a
single bad recent month, and the BTC carry report provides a more directly
matched, lower-beta alternative.

**Reverse condition.** Reopen this deprioritization only after a separately
frozen, untouched forward study records at least 20 completed trades, positive
net return in each of two chronological windows, positive stress return in
each, profit factor `>= 1.10`, and no worse drawdown than the zero-cash
benchmark. A lower fee assumption, a removed losing asset/month, or a favorable
OHLC path is not reversal evidence.

## Pinned code and public references

- Repository pin: [`3eb4117b92ddbfc7d44c97ffeb8c499255f41dc3`](https://github.com/Achi1984/meridian/tree/3eb4117b92ddbfc7d44c97ffeb8c499255f41dc3).
- Existing carry report and forward sizing: [`research/BTC-FUNDING-CARRY.md`](https://github.com/Achi1984/meridian/blob/3eb4117b92ddbfc7d44c97ffeb8c499255f41dc3/research/BTC-FUNDING-CARRY.md).
- Existing paper evidence contract: [`docs/strategy-lab/PAPER_FIRST_EVIDENCE_CONTRACT.md`](https://github.com/Achi1984/meridian/blob/3eb4117b92ddbfc7d44c97ffeb8c499255f41dc3/docs/strategy-lab/PAPER_FIRST_EVIDENCE_CONTRACT.md).
- Existing paper arena protocol: [`docs/strategy-lab/PAPER_ARENA_PROTOCOL_20261016.md`](https://github.com/Achi1984/meridian/blob/3eb4117b92ddbfc7d44c97ffeb8c499255f41dc3/docs/strategy-lab/PAPER_ARENA_PROTOCOL_20261016.md).
- Baker, Bradley & Wurgler, *Benchmarks as Limits to Arbitrage: Understanding the Low-Volatility Anomaly*, Financial Analysts Journal (2011), [doi:10.2469/faj.v67.n1.4](https://doi.org/10.2469/faj.v67.n1.4).
- Frazzini & Pedersen, *Betting Against Beta*, Journal of Financial Economics (2014), [doi:10.1016/j.jfineco.2013.09.010](https://doi.org/10.1016/j.jfineco.2013.09.010).

The public papers support the broad rationale that constrained investors can
create persistent low-beta/low-volatility premia; they do not establish that
BTC funding carry, this venue pair, or this cost model is profitable.
