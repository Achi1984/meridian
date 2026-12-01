# LowVol V2 forward cohort — 5 December 2026

## Frozen registration

This is a new, distinct public-market shadow cohort. Its start and warmup were
committed before the start boundary and before any prices from the cohort are
known. The failed October cohort remains unchanged and is not imported,
restarted, or backfilled.

| Field | Frozen value |
| --- | --- |
| Cohort | `lowvol-v2-2026-12-05` |
| Ruleset | `LOW-VOLATILITY-RANK-WEIGHTED-V2-FROZEN` |
| Start | **2026-12-05T00:00:00Z** |
| Warmup start | **2026-11-06T23:00:00Z** |
| Gate | First 12 complete Saturday-to-Saturday weeks, ending **2027-02-27T00:00:00Z** |
| Canonical collection | Sunday 02:15 UTC; existing Sunday 08:15 and 11:15 UTC retry slots |
| First due run | **2026-12-06T02:15:00Z** |
| Weekly writer | `MERIDIAN Low-Volatility V2 Prospective Shadow` GitHub Actions workflow, using the GitHub Actions bot |
| Evidence branch | `research/low-volatility-rank-weighted-v2-prospective-evidence` |

The start is defined in
[`LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json`](../../research/LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json)
and SHA-256 pinned by the coverage module. The frozen V2 universe, signal,
weights, funding accounting, costs, and gate criteria are unchanged.

## Publication and failure handling

The scheduled publisher writes only under
`research/prospective/low-volatility-rank-weighted-v2/cohorts/lowvol-v2-2026-12-05/`.
The October cohort's `snapshots/` and `LATEST` are not touched. One append-only
coverage event is recorded for each attempted due week; expired weeks without
an attempt receive an explicit `MISSING` event. Re-running the same workflow
attempt is idempotent. A week is eligible only when its own
source collection is complete and the writer finalizes it with at least a
60-second bounded canonical-push budget remaining before the 36-hour deadline.
The ledger records collection and writer-finalization timestamps, the deadline,
and the reserved push budget. Immediately before pushing, the writer records a
timestamped `publication-gate.json` artifact and bounds the push timeout by the
remaining deadline (with a one-second minimum push window, one-second safety
margin, and a 30-second maximum). The implementation's pinned writer CLI is
preserved before switching to the evidence branch, so the evidence tree does
not need to contain or execute implementation code.
If the gate finds insufficient time, it blocks the write; an evidence-tip
change or rejected push also blocks canonical replacement while artifacts
retain the diagnostic.

Coverage distinguishes `PENDING`, `COMPLETE`, `INCOMPLETE`, `LATE`, and
`MISSING`. A missed or late week is never promoted to eligible by a later
archive download. Incomplete collector runs or evaluator integrity failures still publish their
timestamped error and coverage ledger, but do not produce a performance
snapshot or eligible observation.

The break found in scheduled run
[46299811182](https://github.com/Achi1984/meridian/actions/runs/46299811182)
was a 404 for Binance Vision's daily funding archive for BTCUSDT on
2026-11-01. It stopped the job before artifact upload or canonical publication.
The collector now writes an explicit incomplete source manifest and exits
nonzero; the workflow continues only far enough to publish the failure and
weekly coverage status. No alternate source or reconstructed observation is
substituted.

## Verifying the first publication

After the first scheduled attempt, inspect the run and its `snapshot` job (if
the public archives were complete). Then verify the immutable cohort ledger:

```sh
git fetch origin research/low-volatility-rank-weighted-v2-prospective-evidence
git show origin/research/low-volatility-rank-weighted-v2-prospective-evidence:research/prospective/low-volatility-rank-weighted-v2/cohorts/lowvol-v2-2026-12-05/weekly-coverage.json
```

For the first run, verify `cohortId` is `lowvol-v2-2026-12-05`,
`prospectiveStart` is `1796428800000`, `boundaryStatus` and its recorded
timestamp are present, all 12 future weeks remain `PENDING`, and
`eligibleWeekStarts` is empty. The first outcome week can become eligible only after the start-boundary
snapshot is complete and the 2026-12-12 cutoff has itself been collected and
published within its 36-hour window. A 404 or missed run must instead be visible as
`INCOMPLETE`, `LATE`, or `MISSING`, with no eligible week added.

This is shadow observation only. It authorizes no account access, Paper order,
live order, capital allocation, or automatic promotion.
