# BTC daytrader stop observation, 3 December 2026

The 19:30 Vienna short setup was blocked by the BTC volume rule. Replaying the existing model at recorded bid/ask snapshots gives a 40% first profit at 21:00:25.288, followed by a stop on the remaining 60% at the 21:15:25.204 observation. The risk interval studied here begins at the first profit. The stop was 51,759.41862509993 USDT. The replay represents a hypothetical position.

The first confirmed minute containing a last trade at or above the stop began at 21:10 Vienna. The preceding minute high was 51,725.5. The 21:10 minute opened at 51,697.1, reached 52,845.0, and closed at 52,837.1. A retrospective minute-close check has this evidence at 21:11 plus publication latency. These candles contain neither order-book liquidity nor execution receipts.

A separate check of all 60 confirmed trade candles at one-second resolution within that minute places the first crossing in the second starting at 21:10:06. Its high was 51,762.9 USDT. This evidence becomes available after 21:10:07 plus publication latency. [OKX second candles](https://www.okx.com/api/v5/market/history-candles?instId=BTC-USDT-SWAP&bar=1s&after=1796328660000&limit=61)

Run from the repository root:

```sh
python scripts/research/daytrader_stop_touch.py \
  --input research/results/daytrader-stop-20261203-candles.json \
  --side short --stop 51759.41862509993 \
  --activated-at 1796328025288 --until 1796328925204
```

[Recorded quarter-hour quotes](https://github.com/Achi1984/meridian/blob/4358da256bca4c6c8fee92a8efc46cb616aee42b/short-radar.json) · [OKX BTC-USDT-SWAP minute trade candles](https://www.okx.com/api/v5/market/history-candles?instId=BTC-USDT-SWAP&bar=1m&after=1796328960000&limit=100). The fixture retains the 16 rows from 21:00 through 21:15 Vienna. The closing boundary excludes the unfinished final minute.
