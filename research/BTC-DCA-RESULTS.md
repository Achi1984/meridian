# BTC futures add-on replay, 10 December 2026

All three books lost money in both calendar years. In the 2025 retrospective, the smaller starter alone lost 66.31 USDT. Adding after a confirmed pullback cost another 1.64 USDT. Adding to winners contributed 3.14 USDT. At twice the execution cost both add legs lost money. Full-size single-entry performance alone does not isolate the effect of an add.

Results in USDT, with 1,000 USDT assigned independently to every arm and year. Drawdown uses hourly modeled liquidation equity. No open ideas remained at either year-end.

| Year | Rule | Closed ideas | Add requests / fills | Starter net | Add net | Whole book net | Max drawdown | Net, two biggest winners removed | Whole book net, 2× costs |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2024 | Single | 119 | 0 / 0 | -66.54 | 0 | -66.54 | 10.6% | -119.06 | -140.20 |
| 2024 | Pullback | 119 | 32 / 25 | -48.88 | -4.09 | -52.97 | 8.7% | -96.57 | -96.26 |
| 2024 | Winner | 119 | 44 / 30 | -48.88 | -12.48 | -61.36 | 7.9% | -98.81 | -105.97 |
| 2025 | Single | 110 | 0 / 0 | -81.65 | 0 | -81.65 | 8.4% | -138.18 | -158.23 |
| 2025 | Pullback | 110 | 24 / 20 | -66.31 | -1.64 | -67.95 | 7.0% | -104.69 | -105.19 |
| 2025 | Winner | 110 | 31 / 28 | -66.31 | +3.14 | -63.17 | 7.1% | -103.30 | -108.14 |

In 2025, the pullback arm rejected one request on combined risk and three on remaining notional or stop room. Winner adds had two risk rejections and one notional/stop rejection. The single-entry arm exceeded the planned 5 USDT loss on five completed ideas in 2024 and two in 2025. Neither add arm exceeded it in the observed normal-cost replay.

The [frozen protocol](BTC-DCA-PROTOCOL.md) preceded source acquisition. The source receipt contains 18,264 completed public OKX hourly candles, including 720 warm-up hours, and 2,193 realized funding settlements. Fees and cross-spread slippage are modeled, as are settlement notionals. Candle gaps and missing expected settlement receipts halt replay. The 2024 market period was previously studied in Meridian; 2025 is a separately evaluated historical period.

[Original frozen source artifact](https://github.com/Achi1984/meridian/actions/runs/48525574607/artifacts/16395370838). Extract btc-dca-input.json and verify SHA-256 87d2d2d9f54d6f760f499abd68c1fa768c17b812d0fe776951e2983bd53522b5. Run the following to generate the full episode journal, including every check, mark and risk overrun:

```sh
python scripts/research/btc_dca_replay.py btc-dca-input.json btc-dca-report.json
```

The dedicated GitHub workflow can also recollect the public history and reports its digest. Revised exchange data may have a different digest. This project has no runtime link to the Top-100 runner, a demo account or any exchange order endpoint.
