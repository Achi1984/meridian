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

This is a paper-only candidate, not a new runner or live strategy. The
same-venue 21-settlement filter, matched quantities, and 29 November–29
December window already belong to the active `btc_funding_carry.py` cohort
and its public report at the pinned revision below. This memo does not create
a duplicate cohort. It is intentionally different from the already-tested
multi-asset cross-venue spread families:
it is one BTC pair, same-quantity delta neutral, and uses a settlement-average
filter rather than a venue-spread direction rule.

**Existing measured evidence (not validation).** The pinned report
[`research/BTC-FUNDING-CARRY.md`](../../research/BTC-FUNDING-CARRY.md) reports
the fixed filter at **+8.89 USDT** in 2025 and **+2.90 USDT** in 2026, still
**+5.59** and **+1.21** at double modeled costs. The report also records
important omissions (intraday liquidation, lot rounding in the original
replay, exchange failure, and unpaired fills), so these figures do not
demonstrate future profitability.

## Running forward protocol

The cohort's [original report](https://github.com/Achi1984/meridian/blob/3eb4117b92ddbfc7d44c97ffeb8c499255f41dc3/research/BTC-FUNDING-CARRY.md) defines these operating rules.

| Item | Original cohort rule |
| --- | --- |
| Decision | Calculate the arithmetic mean of the last 21 completed settlements available at the decision. Enter at a mean of at least 0.008% per settlement and exit at a mean of zero or below. The model uses hourly opens one hour after settlement. |
| Size | Start with 1,000 USDT paper equity. Each leg starts at no more than 40% of equity. Round down at the more expensive leg in 0.0001 BTC increments and use the same BTC quantity on both legs. Skip quantities below the paired minimum. |
| Costs and valuation | Apply 13 bp to spot and 8 bp to the swap per fill, including 3 bp modeled slippage on each. Reserve estimated exit costs. Funding accrues only for a position already open through settlement. |
| Window and benchmarks | Use OKX BTC-USDT spot and BTC-USDT-SWAP from 29 November 16:00 UTC through 29 December 16:00 UTC, inclusive of settlement times. Compare cash and BTC spot buy-and-hold at matching timestamps. |

### Proposed checks for a future evaluation

The original cohort continues under the rules above. Register any new evaluation criteria before applying them to a future sample.

- Record source-timestamped full-size quotes for both legs and the elapsed time between paired executions. Retain missing quotes, unmatched legs and unresolved marks explicitly. Model results and observed execution evidence have separate records.
- Report at least 10 completed paired entries and 20 active settlement intervals before evaluating the proposed activity threshold. A smaller sample is `INSUFFICIENT_ACTIVITY`.
- Proposed loss limits for a new paper cohort would pause entries after a 2% one-day net-equity loss or a 10% drawdown from peak equity. An evaluation of the existing cohort may describe these breaches retrospectively.
- Evaluate net USDT return, drawdown, turnover, fees, funding, basis and unmatched exposure against cash, BTC spot and a doubled-cost scenario. Positive results with missing evidence remain inconclusive.

## 2 December 2026 review addendum

The independent Claude review does not change the candidate or authorize a
new run. The same completed 21-settlement sample may report the **median
funding rate** and **fraction of settlements with positive funding** as
descriptive diagnostics only; neither is an expectancy estimate, a gate, or
evidence independent of the existing cohort. The 2026 replay's filtered result
was **+2.90 USDT**, but only **+1.21 USDT** under its double-cost scenario
([published report](../../research/BTC-FUNDING-CARRY.md)); that small stressed
surplus warrants caution, not promotion.

The status boundary is therefore:

- **Historical evidence:** the published Binance replay, including its
  filtered and double-cost results and stated omissions.
- **Originally predeclared:** the 21-settlement `>= 0.008%` entry filter,
  `<= 0` exit, matched BTC quantities, hourly post-settlement observations,
  40%-per-leg sizing, OKX lot sizing, and 2026-11-29 through 2026-12-29
  window in the existing cohort.
- **Newly proposed checks:** paired-quote completeness, the 2% daily/10%
  high-water loss pauses, the 10-entry/20-interval minimum, and the
  median/fraction-positive diagnostics. These cannot be described as
  prospectively frozen for already published observations.

For avoidance of doubt, exits in the separate emerging spot portfolio use the
actual held size after its 100-USDC paper entry, including failed entries or
exits. That accounting is unrelated to BTC carry's per-leg notional and must
not be combined with this memo's results.

## Deprioritize: tested BTC directional/grid variant family

Stop spending research budget on parameter tweaks to the BTC grid/directional
family. The pinned dynamic-grid report
[`research/DYNAMIC-GRID-PROXY-V1-RESULT.md`](../../research/DYNAMIC-GRID-PROXY-V1-RESULT.md)
measured **-8.07%** net return, **-18.50%** under stress, and **32.97%**
maximum drawdown for its best predeclared `GEO_0p02_H5` candidate; both tested
intrabar path modes remained negative. This deprioritization applies to that
tested dynamic-grid parameter family, not every possible grid hypothesis.
The near-zero drawdown of idle cash is only a benchmark diagnostic, not a
practical risk threshold or evidence that the grid's 32.97% drawdown is
acceptable. The BTC carry report provides a more directly matched, lower-beta
alternative.

**Reverse condition.** Reopen this deprioritization only after a separately
frozen, untouched forward study of the same tested variant family records at
least 20 completed trades, positive net return in each of two chronological
windows, positive stress return in each, profit factor `>= 1.10`, and
drawdown within its predeclared practical risk limit. A lower fee assumption,
a removed losing asset/month, a retroactive rule change, or a favorable OHLC
path is not reversal evidence.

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
