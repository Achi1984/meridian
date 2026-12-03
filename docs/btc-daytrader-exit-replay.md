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
all remaining quantity at TP1. The archived reference, replayed reference, and
variant close paths must each have nonempty, finite, positive fractions
that sum to one. There is no parameter search. Quote gaps over 16 minutes are
counted, never filled by
interpolation, and disqualify a case unless the archived missed-scan ranges
cover every missing 15-minute close slot inside the gap. Missing, future,
conflicting, and wrong-side exit evidence, incomplete fill paths, entry-side
differences, uncovered slots, and unreproduced reference cases are reported
separately. An open position is not projected to a hypothetical close. Only
paired archived trades contribute to the long/short sums.

## Reproducible CLI

Use the complete source commit and archived state from the same commit:

```sh
git show 13af0825f3bf644c8edc71cef3d428e57d39f5d3:short-radar.json \
  > /tmp/short-radar.json
python3 scripts/research/btc_daytrader_exit_replay.py \
  --revision 13af0825f3bf644c8edc71cef3d428e57d39f5d3 \
  --input /tmp/short-radar.json \
  --output /tmp/btc-daytrader-exit-replay.json
```

The report pins both that revision and the SHA-256 of the exact input bytes.
The source archive blob at that revision is
`16217dcae2deea10a98cda48a7e8b2ec98f6e08b`; the archived file's SHA-256 is
`06b4ad0ccc38fc5c2e3688e31a9ef781eb6ad39dc2e257b69813fdf11158d982`.

## Archived example run

Running the CLI on that archived file produced:

| Coverage/result | Value |
|---|---:|
| Quote observations retained | 353 |
| Closed Daytrader entries retained | 5 |
| Paired / excluded | 1 / 4 |
| Paired long / short | 1 / 0 |
| Missing / future / conflicting exit quote | 0 / 0 / 0 |
| Wrong-side exit evidence / non-reproducible reference | 1 / 1 |
| Entry-side differences | 3 |
| Quote gaps > 16 minutes / covered missing 15-minute slots | 8 / 9 |
| Uncovered missing slots | 0 |
| Reference / full-at-TP1 paired net | 0.1159756587 / 0.1159756587 USDT |
| Paired variant minus reference | 0 USDT |

Paired and excluded trade counts by UTC entry day and side:

| UTC trading day | Side | Paired | Excluded | Exclusion reasons |
|---|---|---:|---:|---|
| 2026-11-30 | Long | 1 | 0 | — |
| 2026-11-30 | Short | 0 | 0 | — |
| 2026-12-01 | Long | 0 | 1 | Entry quote side/price difference |
| 2026-12-01 | Short | 0 | 0 | — |
| 2026-12-03 | Long | 0 | 1 | Entry quote side/price difference |
| 2026-12-03 | Short | 0 | 2 | One entry quote side/price difference; one wrong-side exit and non-reproducible fill |

The one paired trade was a long stopped out by timeout. Its saved execution
side, price and PnL reproduced. TP1 was not reached, so both arms returned the
same net for this one case; this does not establish that the exits are
generally equivalent. Three entries did not match the contemporaneous recorded
entry-side quote. One short exit disagreed with the correct ask-side quote and
its reference fill did not reproduce. These cases are excluded; no outcomes
are inferred for them. The nine covered missing slots explain the eight quote
gap intervals; no price path or additional trade is synthesized.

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
variant, stop priority, complete fill fractions, exact reference-fill checks,
missing/future/conflicting/wrong-side exit evidence, partial missed-slot
coverage, daily/side grouping, and SHA pin validation.
