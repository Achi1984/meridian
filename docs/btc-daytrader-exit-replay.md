# BTC Daytrader sampled-quote exit replay

This offline-only study compares the archived staged BTC Daytrader exits with
one predeclared alternative: close the full remaining position on the first
sampled TP1 quote. Both arms use the archived entry price and quantity, the
same top-of-book exit side, the producer's 8 bp per-side fee, and the original
stop and 16 × 15-minute timeout. PnL is realized USDT **before funding**.
It does not change the dashboard, bot, or live execution.

The study reads `marketTrend.daytrader.trades` and
`marketTrend.entryComparison.journal` from one archived `short-radar.json`.
The latter contains timestamped OKX `BTC-USDT-SWAP` bid/ask quotes and explicit
missed-scan markers. A long enters at ask and exits at bid; a short enters at
bid and exits at ask. Entry and saved fill prices must match those sides on a
quote observed no more than one second earlier. Reference fills must match
replayed reason, fraction, price, timestamp (within one second), and net PnL
(within `1e-8` USDT) before a case is paired.

The reference arm applies sampled stop first, then timeout, then TP1 (40%) and
TP2 (30%), including the producer's breakeven and trailing-stop updates. The
alternative uses the same stop-first and timeout-first ordering, but closes
all remaining quantity at TP1. There is no parameter search. Quote gaps over
16 minutes are counted, never filled by interpolation, and disqualify a case
unless the archive explicitly records the missed scan interval. Missing entry
or fill quotes, entry/exit side differences, unexplained gaps, and unreproduced
reference cases remain separate counters. An open position is not projected
to a hypothetical close. Only paired archived trades contribute to the
long/short sums.

## Reproducible CLI

Use the complete source commit and archived state from the same commit:

```sh
git show b820f1fdf9bc63dcf5c50fe72fc564fe9b89b8a1:short-radar.json \
  > /tmp/short-radar.json
python3 scripts/research/btc_daytrader_exit_replay.py \
  --revision b820f1fdf9bc63dcf5c50fe72fc564fe9b89b8a1 \
  --input /tmp/short-radar.json \
  --output /tmp/btc-daytrader-exit-replay.json
```

The report pins both that revision and the SHA-256 of the exact input bytes.
The source archive blob at that revision is
`f7ab2453f114b1f0c5a97951c2259a9e2da80b36`; the archived file's SHA-256 is
`ff104198e778b8a0462c85b1c22a76aafcb2ab984471177a24d998062150fef1`.

## Archived example run

Running the CLI on that archived file produced:

| Coverage/result | Value |
|---|---:|
| Quote observations retained | 113 |
| Closed Daytrader entries retained | 1 |
| Open position excluded | 1 |
| Paired long / short | 1 / 0 |
| Missing entry / fill quotes | 0 / 0 |
| Entry / exit side differences | 0 / 0 |
| Quote gaps > 16 minutes / explicitly missed intervals | 8 / 8 |
| Unexplained-gap / non-reproducible reference cases | 0 / 0 |
| Replayed reference exit | Long, full timeout close |
| Reference / full-at-TP1 net | 0.1159756587 / 0.1159756587 USDT |
| Paired variant minus reference | 0 USDT |

The entry and exit prices each matched their archived execution side on a quote
observed about 0.2 seconds earlier. The fills and PnL reproduce within the
declared tolerances. TP1 was not reached, so the two arms coincide for this
single observed trade; this is not evidence that the exits are generally
equivalent. The eight explicit missed intervals are reported as coverage
limitations; no price path or additional trade is inferred from them.

The quote journal is bounded to 672 rows by its producer and does not contain a
lifetime quote count. The report therefore identifies its truncation status as
unknown. Closed-trade coverage is likewise limited to the archive's retained
trade journal; no missing trades are synthesized.

## Deterministic tests

```sh
cd scripts/research
python3 -m unittest -v test_btc_daytrader_exit_replay
```

The tests cover long/short quote-side selection, staged exits and the TP1
variant, stop priority, exact reference-fill checks, explicitly marked versus
unexplained gaps, missing quotes, side differences, and SHA pin validation.
