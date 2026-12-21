# V12.133 · Paper state acceptance (read-only)

Issue #2209. This offline tool inspects **21 existing V12 snapshots**:
14 single-market Reversal accounts (nine paper, five forward), two 5,000 USDT
portfolios, Maker, Young fixed/adaptive, and the two daily Phase accounts. It
does not replace the scheduled Reversal board or any existing risk controls.
No network access, new schedule, execution, or account write.

## Reproduce

Obtain the public `state.json` for each of the branch names in `SPECS` at the
chosen observation time. Use the actual Git blob SHA from the GitHub contents
API. Bundle raw file strings **without reserialization** as:

    {"v12-algo-paper": {"blob_sha": "<40 hex characters>", "raw": "<state.json text>"}}

Omit an unavailable branch; do not fabricate its state. Keep the unmodified
bundle and exact UTC observation cutoff in the operator's research evidence.
Do not place real account snapshots or credentials in the bundle.

    python3 scripts/paper133/audit.py bundle.json --as-of-ms 1797877500000 > report.json
    python3 -m unittest discover -s scripts/paper133 -v

SHA checks establish that a raw file matches the supplied blob identifier,
not independent authentication of a repository, clock, data-provider contract
or every ledger event. The input must be acquired by a trusted operator.
The small fixed manifest deliberately rejects other versions and branches.

## Read the report

- Missing or invalid snapshots have no fabricated values. Stale states retain
  their reported historical metrics but are not current. A fresh row means
  the stored observation is recent, **not** that the process is healthy.
- Intraday states use a 60-minute observation-age threshold (as on the
  Reversal Board). Daily Phase accounts have a 03:00 UTC observation deadline
  (the existing early entry cutoff), a 30-hour heartbeat age cap, and a
  separate pre-start/warmup state. This is diagnostic only.
- Total net is equity less the actual initial virtual capital. The Reversal
  and basket `net` field represents realized net; Maker, Young and Phase
  also expose `realized`, while their `net` is equity minus initial.
  An open position can make these differ. Source cost/funding counters
  have different inclusions; missing fields remain null. Stress values
  are source equity-under-stress less initial, not independent recalculation.
- A zero-position, zero-close snapshot is not a profitable strategy; a
  positive blocked count records observed blocks, not their cause. Pending,
  paused and halted are separate from freshness. Young and Maker report
  eligible/universe coverage only where those sources publish it.
- A daily pause can coexist with fresh data. This report does not rank or
  sum portfolios, compare unequal periods, certify a strategy, establish net
  PnL independently, certify the Winners Filter, or promote to live.
  The historical V12.120 0/32 result remains a separate research result.
