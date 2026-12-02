# Emerging-spot holding replay

Reproduce the checked-in report from the repository's available input:

```sh
node research/run-emerging-spot-holding-replay.mjs > research/results/emerging-spot-holding-replay.json
```

The only local input compatible with the existing paired accounting engine is
`scripts/emerging-spot-paper/fixture.json`. It is a synthetic two-day fixture,
not a historical discovery or quote/depth archive. Accordingly, the report
labels its results `synthetic-fixture` and marks the 7-, 30-, and 90-day
historical comparisons `insufficient_evidence`; its simulated open positions
and proceeds are not historical performance.
Per-arm realized proceeds include closed fills only; realized return is their
aggregate net P&L divided by their aggregate entry cost.

The replay preserves first-signal universe membership and only uses a quote in
its own chronological snapshot. A disappeared signal is not re-added from a
current list, a missing quote does not create a fill, and each eligible entry
is identical across the four arms. The existing synthetic engine's costs are
10 bp fee plus 10 bp adverse impact per side, in addition to the quoted spread;
these are modeled assumptions, not venue fees. The report includes per-arm
mature paired counts, realized net proceeds and return, open/unpriced cases,
and excluded events with reasons.

No historical emerging-spot snapshot/depth archive is present in the checkout.
The issue description reports 899 emerging-band assets excluded for
`insufficient_history` and zero forward paper entries at its 19:36 snapshot.
That count is carried as reported context only; the individual records are not
locally archived or replayed. Do not treat this fixture report as an estimate
for that snapshot; a point-in-time archive is required before historical
results can be computed.
