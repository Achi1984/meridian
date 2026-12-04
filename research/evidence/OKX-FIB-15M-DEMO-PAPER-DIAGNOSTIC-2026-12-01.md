# OKX Fib 15m demo vs paper offline diagnostic

Pinned snapshot: `research/evidence/okx-fib-demo-2026-12-01.json`

Reproduce:

```sh
node scripts/research/okx-fib-15m-reconcile.mjs research/evidence/okx-fib-demo-2026-12-01.json
```

## Required partitions (15m only)

- Executed matched closed pairs: `2`
- Paper-only signals: `1`
- Demo unfilled/rejected: `0`
- Demo open/reserved: `0`
- Records missing required cost evidence: `0`

## Matched closed comparison (observed values only)

| Bar (UTC) | Side | Paper basis net | Demo after fees | Demo funding | Demo net | Basis delta | Funding delta | Total delta |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-11-30T01:15:00.000Z | sell | -0.048061340 | -0.064990185 | 0.000000000 | -0.064990185 | -0.016928845 | 0.000000000 | -0.016928845 |
| 2026-11-30T23:00:00.000Z | buy | 0.216068930 | -0.012262350 | 0.000000000 | -0.012262350 | -0.228331280 | 0.000000000 | -0.228331280 |

## Largest winner concentration

- Total observed demo net: `-0.077252535 USDC`
- Largest winner contribution: `0.000000000 USDC` (none in this snapshot)
- Demo net without largest winner: `-0.077252535 USDC`

## Constraints applied

- Uses the existing `matchFibDemo()` identity `(frame, bar, side)`.
- Never infers fills from missing entry/exit fill evidence.
- Never imputes missing cost fields (including funding) as zero.
- Quantity normalization is reported separately and requires explicit BTC size evidence; contract-only sizes are not converted implicitly.
