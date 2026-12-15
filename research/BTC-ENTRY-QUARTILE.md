# BTC confirmation-close experiment

One rule, fixed before running this comparison. After all ordinary BTC hybrid setup checks pass, measure the prior completed one-hour confirmation candle. A long may enter at the following hourly open if close >= low + 0.75*(high-low). A short may enter if close <= low + 0.25*(high-low). Accept equality and reject a zero range. Measure before the modeled entry; never use the entry candle's high, low or close to select a trade.

Compare independently funded 1,000 USDT single-entry books. Preserve the existing DCA single-entry sizing (5 USDT planned stop risk, 500 USDT gross notional cap), identical exits and funding, 5 bp fees and 3 bp slippage per side. Repeat with both execution costs doubled. No adds. Classify every original episode including any open terminal exposure by the frozen rule. Separately replay a filtered account from cash to capture possible newly available entries, and compare by exact entry timestamp and direction. Report realized/open/net, drawdown and event counts. Never treat a matched subset as the standalone account without reconciliation.

Two fresh, nonoverlapping BTC-USDT-SWAP books: January–December 2025 is known from the DCA study. January–October 2026 (1 January inclusive to 1 November exclusive, UTC) is fixed now as a separate historical evaluation. No claim that these markets have never been analyzed elsewhere. Each window has 30 days of warm-up. No parameter tuning, forward activation or runtime configuration changes.

## Results

All figures are modeled net USDT per 1,000 USDT paper book. Every episode was closed by its period end. The 2025 normal-cost original reconciles with the earlier DCA study (110 trades and −81.65 USDT).

| Period | Execution cost | Original trades | Original net | Original drawdown | Filtered account trades | Filtered net | Filtered drawdown | Net difference |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2025 | Normal | 110 | −81.65 | 8.39% | 75 | −26.93 | 5.67% | +54.71 |
| 2025 | Double | 110 | −158.23 | 15.82% | 75 | −79.63 | 9.04% | +78.61 |
| Jan–Oct 2026 | Normal | 116 | −20.49 | 8.18% | 76 | +17.84 | 5.11% | +38.32 |
| Jan–Oct 2026 | Double | 116 | −100.58 | 14.68% | 76 | −37.08 | 7.86% | +63.50 |

In 2025, the 72 accepted original trades totaled −18.42 USDT and the 38 rejected trades −63.22 USDT. Skipping trades freed a slot three times, costing another 8.51 USDT. In January–October 2026, 71 accepted originals totaled +25.34 USDT and 45 rejected originals −45.83 USDT. Five additional entries cost 7.50 USDT in total. Neither standalone path displaced an otherwise accepted original trade in these windows. The filtered 2026 result drops to −58.24 USDT after excluding the two largest closed winners; in 2025 it falls to −83.47 USDT. This is evidence for better selection in the tested periods, with weak robustness of the absolute profit.

Download [frozen source](https://github.com/Achi1984/meridian/actions/runs/48570044855/artifacts/16417230863) from the protocol commit preceding result access. SHA-256 of the extracted JSON is 85295953cbec960298b161ce6428627544effc701480cfaea9a139d5014cc691. It holds 16,776 complete hourly candles and 2,007 funding receipts. Run `python scripts/research/btc_entry_quartile.py btc-entry-input.json btc-entry-result.json` for the trade-level breakdown. A fresh workflow collects the same date range and reports a new digest if the venue revises history.
