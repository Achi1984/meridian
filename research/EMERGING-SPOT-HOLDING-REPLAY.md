# Emerging-spot holding replay

Reproduce the synthetic reference report:

```sh
node research/run-emerging-spot-holding-replay.mjs > research/results/emerging-spot-holding-replay.json
```

This is the separate, synthetic two-day reference. It is not historical
discovery or quote/depth evidence, and its simulated positions are not
historical performance.

Reproduce the checked-in commit-pinned recorded interval separately:

```sh
node research/run-emerging-spot-holding-replay.mjs --recorded research/data/emerging-spot-recorded/manifest.json > research/results/emerging-spot-holding-recorded-replay.json
```

`research/data/emerging-spot-recorded/manifest.json` pins four compressed
`spot-discovery.json` blobs and their corresponding
`emerging-spot-paper.json` reports to exact commits on `paper-dashboard-data`.
Each original Git blob ID and SHA-256 is checked before replay. The recorded
window spans about 90 minutes on 2026-12-02. Coverage, the emerging-band
`insufficient_history` count, and universe dropouts are calculated separately
from each recorded snapshot; the resulting 899 count is data-derived, not
hard-coded in the replay engine.

All four snapshots contain zero discovery signals and zero archived depth
observations. The recorded result therefore has zero paired entries and zero
fills, which is a valid result, not an estimate of returns. Snapshot candles,
tickers, cached paper status, and quote-feed metadata are not executable depth.
Optional depth input is accepted only as a separately commit-pinned archive
with source and receive timestamps no later than its paired paper report.
Without that evidence the replay never creates fills. The 7-, 30-, and
90-day horizons are explicitly `insufficient_evidence` because the recorded
window is shorter than each holding period.

Both replay modes preserve chronological membership and never re-add a dropped
asset from a current list. Mature paired counts, realized net proceeds/return,
open/unpriced positions, and excluded events are reported per arm. Synthetic
results use the fixture engine's modeled 10 bp fee plus 10 bp adverse impact
per side; recorded replay reuses the forward engine's modeled 20 bp fee per
side. Neither cost model is a verified venue fee.

To build the bundle directly from a local data-branch checkout, follow the
[Scout exporter instructions](../docs/spot-discovery.md#scout-offline-recorded-holding-replay).
The manifest records the requested interval and the earlier checkpoint history
needed to reproduce its starting positions.

For a native forward run, download the original
`emerging-spot-paper-depth-<sha256>.json.gz` from the exact paper-report
commit. Keep the content-addressed basename. Add a `depthPin` alongside
the discovery and paper pins with that paper commit's SHA and timestamp,
the Git blob SHA of the gzip file, and the SHA-256 of those same compressed
bytes. Discovery and paper pins still identify the original JSON bytes.
Run the same `--recorded <manifest.json>` command above, starting at an
archive containing the initial checkpoint and supplying subsequent runs in
order. Unavailable observations and successful runs without a quote are
included in the comparison.

For a large recorded manifest, write per-slot coverage and excluded events to a
separate JSONL file while keeping the summary compact:

```sh
node scripts/emerging-spot-paper/run.mjs --recorded manifest.json --details-jsonl slots.jsonl > summary.json
```

The details path must be new. It becomes visible after the entire manifest
validates, so a failed run can be retried with the same output path.

Large summaries count missing five-minute publication slots between the first
and last timestamped slot. If any snapshot lacks an explicit slot timestamp,
the missing-slot count is null. Horizon coverage measures elapsed time. Mature
paired entries and realized exits are reported separately for each strategy.
