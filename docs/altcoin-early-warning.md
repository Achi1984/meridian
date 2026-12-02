# Six-coin early-warning pilot

Replay the fixed #1926 hypothesis with a local clone containing the complete
`paper-dashboard-data` history and its `spot-discovery.json` blobs. The command
reads immutable Git publications and emits JSON on stdout.

```sh
python3 scripts/research/altcoin_early_warning.py --repo /path/to/data-clone --revision FULL_COMMIT_SHA --limit 48
python3 -m unittest discover -s test -p test_altcoin_early_warning.py
```

The six CoinGecko IDs are ethereum, solana, ripple, dogecoin, cardano and
chainlink. Eligible verified USDT spot observations have a positive open, close
and quote volume. Only first-seen five-minute bars qualify. Twelve immediately
preceding bars from the same market provide the baseline. Their maximum close
divided by their minimum close must be at most 1.03. The current quote volume
must be at least twice their median. The current close must exceed both every
baseline close and its own open and be at most 1.05 times the first baseline
close. Each coin has a 60-minute cooldown from warning publication.

The decision time is the Git committer timestamp (one-second resolution).
The outcome is a subsequent five-minute close at least 10% above the reference
close during the 60 minutes after publication. Lead time runs from publication
to the first qualifying candle close. A mature label requires the whole
horizon and all expected closes from the same market. Unknowns and immature
windows remain visible. Baseline counts include all eligible coin-windows,
including overlapping windows. Raw matches include cooldown-suppressed
matches. Each emitted episode records the exact publication and outcome.
A short archive slice starts with empty history and cooldown state. Include
the same warm-up for reproducibility. This model emits research observations.
Rank-band, order-book and sell/short hypotheses require separate evaluations.

## Prospective observation

Each successful discovery run can publish `spot-discovery-early-warning.json`
on `paper-dashboard-data` in the same commit as the main report. Match its
`observedAt` to the current report before using it. When publication sizes
approach the existing limits the core scanner takes priority and an earlier
sidecar can remain in the tree. Fetch the commit that changed the matching
sidecar to establish its publication time.

A `candidate` records a rule match and its inclusive acceptable publication
window. Until its introducing Git commit exists the candidate is provisional.
On the next scan, `previousStatus: confirmed` records the original evidence
commit, its actual availability and the closed candle. This confirmation itself
first becomes public in the commit containing the confirmation. The report
observation time and candle close describe the data, not notification delivery.
Cooldown and stale-candidate rejection use the actual Git timestamp. A missing
receipt, failed scan or cold start can reduce coverage. The sidecar only
observes; it is independent of trading signals, orders and watchlist state.
