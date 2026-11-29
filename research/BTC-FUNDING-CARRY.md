# BTC funding carry paper cohort

Independently funded 1,000 USDT model accounts. Buy spot and short the same BTC quantity in a linear perpetual. Initial notional on either leg is at most 40% of equity. The control enters once. The challenger enters when the 21-settlement average is at least 0.008% and exits when the mean reaches zero or below. Both assume fills at hourly opens one hour after a settlement and receive funding only when already in the trade. Net equity reserves estimated exit costs. Spot costs 13 bp and swap costs 8 bp per fill including 3 bp slippage each.

Binance BTCUSDT historical replay, independent starting capital, same fixed rules. The second period was evaluated after the entry rule was fixed.

| Period | Continuous | Filter | Filter at double costs | BTC spot buy and hold |
| --- | ---: | ---: | ---: | ---: |
| 2025-01-08 through 2025-12-31 | +19.59 | +8.89 | +5.59 | -101.15 |
| 2026-01-01 through 2026-10-31 | +7.42 | +2.90 | +1.21 | -118.26 |

Figures are modeled USDT P/L. Cash benchmark zero. Source: Binance Vision BTCUSDT spot candles, USD-M contract candles, mark price candles and funding history. Short results can be sensitive to basis, fees and execution. The simulation excludes cash interest, intraday liquidation, exchange failure, contract lot-size rounding in the original historical run, and unpaired fills. Positive historical results do not establish future profits.

Forward window: OKX public BTC-USDT and BTC-USDT-SWAP, 2026-11-29 16:00 UTC to 2026-12-29 16:00 UTC, inclusive settlement timestamps. Valuation uses confirmed candles and includes a closing cost reserve. Separate venue and prospective observations. Report generation fails on missing prices or an unexpected settlement schedule. No exchange account or order API is used.

### OKX forward sizing

Before the first forward decision on 29 November, the cohort fixed its paired BTC size increment at 0.0001 BTC. OKX reports a 0.01 BTC linear contract with a 0.01 contract minimum and increment. Spot supports 0.00000001 BTC increments and a 0.00001 BTC minimum. Round the entry down at the more expensive leg, use the same executable amount on each leg and skip entries below one paired increment. Recheck both public instrument specifications before publishing each report. A mismatch stops publication to avoid retroactively resizing trades. This models order quantities; liquidity, simultaneous fills and charges in the base currency remain execution uncertainties.

Applying the frozen OKX sizing to the historical Binance prices is a sizing sensitivity test. With --okx-lots, continuous carry netted +19.53 and +7.33 USDT in the two periods above (+17.94 and +5.76 with double costs). The filtered variant netted +8.82 and +2.85 (+5.55 and +1.19 with double costs).
