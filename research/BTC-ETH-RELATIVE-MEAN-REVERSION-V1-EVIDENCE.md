# BTC/ETH four-hour relative mean reversion V1

Offline run on 1 December 2026 using [the frozen replay](https://github.com/Achi1984/meridian/pull/1847) at `4c86de1be9da16702dcf647556ebdefd07fdf21f`. The two prior October–November windows are excluded by the evaluator. Both legs are OKX USDT linear swaps with 100 USDT entry notional per leg. Dates below are UTC.

## Market coverage

Public OKX `market/history-candles` yielded 15,251 completed BTC four-hour bars from 2019-12-16 04:00 and 15,198 ETH bars from 2019-12-25 00:00 through 2026-11-30 20:00. All 15,198 shared timestamps are consecutive. Initial liquidity warmup uses the available shared history. Input is bar open, close and quote-currency volume (`volCcyQuote`, USDT). Every one of the 876 hypothetical fills uses a synchronized open-price proxy. Account-specific fees, historical executable spreads and impact are modeled.

## Results

| Across 219 completed pairs | Sum, USDT | Median per pair, USDT | Positive pairs |
|---|---:|---:|---:|
| Signed price movement | −38.89 | −0.19 | 95 |
| After modeled fees, spread and base impact, before funding | −100.31 | −0.48 | 81 |
| At 20 bp impact per fill, before funding | −267.03 | −1.25 | 52 |

The sums accumulate fixed-size independent pair outcomes. They do not measure compounded account returns. Each of the 100 control draws matched between 203 and 208 signal entries; 219 is the number of completed signals, not the number of matches per draw. For the pre-funding base scenario, 86 draws had a positive median paired signal-minus-control difference, with a median across draw medians of +0.19 USDT. These draws reuse one historical signal set. They do not constitute independent confirmations. The negative outright diagnostic supports deferring a forward rollout of this parameterization.

## Funding limitation

A public official rate-history extract retrieved 272 distinct timestamps per contract. The sampled monthly official BTC archive (`BTC-USDT-SWAP-fundingrates-2026-10.zip`) likewise contains instrument, rate and timestamp. Neither source supplies the exact settlement assessment mark required by V1. Available rates are not injected as zero or valued using a nearby candle. Fully funding-reconciled trades: **0**. Final after-funding distributions remain unavailable. Official sources: [OKX funding archives](https://www.okx.com/historical-data), [OKX V5 API](https://www.okx.com/docs-v5/en/).

## Reproduce

The original frozen input is archived in `research/data/btc-eth-reversion-v1-input.json.gz`. Running the checksum-checked offline summarizer against it and the pinned replay reproduced every reported count, table value and paired comparison with zero discrepancies. A fresh extraction can be made with `python research/prepare_btc_eth_reversion_history.py /tmp/btc-eth-reversion-input.json`.

Decompress with `gzip -dc research/data/btc-eth-reversion-v1-input.json.gz > /tmp/btc-eth-reversion-input.json`. Given the original bundle at `/tmp/btc-eth-reversion-input.json` and the frozen replay module from #1847 at `/tmp/meridian-reversion-replay.py`, run this single command offline:

```sh
python research/summarize_btc_eth_reversion_evidence.py /tmp/btc-eth-reversion-input.json --replay /tmp/meridian-reversion-replay.py
```

The pinned module is `research/btc_eth_relative_mean_reversion_v1.py` at commit `4c86de1be9da16702dcf647556ebdefd07fdf21f`; the `--replay` option may point to that file instead. The command checks the input SHA-256 `9559fb0c5b0a1902bf8235fd5ab56698e4dc3d2abde08e30646af25368f11ac5`, the replay module SHA-256 `e2b001773cca676e80cbc1dfe5757eee3f088d1532dc268f50770a5b4f9dca52`, and its exact ruleset before replaying. It lists each draw's match count and median of the individual pre-funding signal-minus-control differences, paired by `matchedSignalId`; unmatched signals are excluded from that draw. These diagnostics are derived from matched trade cashflows regardless of funding completeness, and are separate from the replay's funding-complete net comparison, which is unavailable here. It reports discrepancies against the recorded rounded table and claims and exits nonzero if they differ. Missing funding remains explicit and no after-funding inference is made. It makes no network calls, venue orders, or recurring jobs.
