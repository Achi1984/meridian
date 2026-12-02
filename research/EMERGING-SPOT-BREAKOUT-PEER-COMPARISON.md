# Emerging-spot breakout peer comparison

Reproduce the read-only comparison from the existing commit-pinned discovery
exports:

```sh
node research/run-emerging-spot-breakout-peer-comparison.mjs \
  research/data/emerging-spot-recorded/manifest.json \
  > research/results/emerging-spot-breakout-peer-comparison.json
```

The loader verifies each compressed export against its pinned Git blob ID and
SHA-256 before the comparison runs. It makes no scanner requests and does not
place orders. This is a gross USD price comparison, not forward-paper PnL.

## Frozen selection

Only distinct `breakout` events with a canonical asset ID and detection rank
from 101 through 1000 are considered. The event is evaluated against the first
recorded snapshot containing it. The signal asset must still be in the same
rank sub-band (101–500 or 501–1000), have a `fresh: true` USD price, and have
complete rank coverage and complete signal history in that snapshot. The
source price timestamp must be no more than 30 minutes old and cannot be later
than the snapshot. Future-dated breakout events are rejected, and duplicate
canonical IDs are not treated as distinct assets.

The comparison group is exactly five distinct assets from that same
sub-band. Assets need fresh, valid USD prices at selection. The signal itself
and other breakout assets detected in the preceding 30 minutes are excluded.
Eligible peers are sorted by absolute rank distance from the signal's
snapshot rank, then lower rank, then canonical ID in code-point order. Fewer
than five eligible peers makes selection incomplete; the group is never
replenished later. Repeated observations of an event ID do not create another
event. A truncated signal list or incomplete rank coverage prevents selection
because either could hide a concurrent breakout or a nearer peer.

## Outcomes and missing data

For each fixed signal/peer asset ID, measure gross percentage price change at
1, 7, and 30 days from the selection snapshot. A later source price must be
fresh at its own snapshot and fall within, respectively, ±6 hours, ±12 hours,
or ±24 hours of the target. Among eligible observations the one closest to the
target is used; equal distances prefer the earlier source timestamp and then
the earlier snapshot. Only snapshots available by the end of the tolerance
interval can supply a price. Re-entry ends a prior confirmed dropout. An outcome is mature only when the recorded window
extends through the end of the full tolerance interval. No interpolation or
future cohort selection is used.

A paired event requires a valid horizon observation for the signal and all
five frozen peers. Its peer return is the arithmetic mean of those five peer
returns; the reported difference is signal return minus peer mean in
percentage points. Missing any member leaves the event incomplete rather than
quietly shrinking the group. Per-horizon output reports maturity, incomplete
observations, paired event and peer-pair sample sizes, and mean returns and
difference. `pairedPeerPairCount` counts every (signal, peer) observation pair,
so it equals `pairedSampleSize × 5`. Rank histories follow canonical IDs.
Duplicate IDs in later snapshots are recorded as identity-data issues, not
classified as asset dropouts. Absence is called a confirmed
dropout only in a complete-coverage snapshot; absence under partial coverage
remains unconfirmed.

## Current pinned window

The checked-in result uses four discovery snapshots from 2026-12-02 and spans
about 90 minutes. All four report zero discovery signals; consequently the
comparison has zero breakout events, zero paired samples, and no performance
estimate. The window does not mature any requested horizon. These zeros are
not evidence that breakouts underperform or match peers.
