# Offline broad-universe early-warning replay

`scripts/research/altcoin_broad_replay.py` is a separate research-only replay,
not the prospective six-coin pilot, an execution system, or evidence of fills.
The `classify` function is copied from PR #1929, frozen commit
`98f3b8cd3e36131eca033b3232ca37e74e6f0ea4`; its 13-bar rule and one-hour
per-asset warning cooldown are unchanged. The broader membership, stricter
evidence checks, and event aggregation here are a separate evaluation protocol.

```sh
python3 scripts/research/altcoin_broad_replay.py \
  --repo /path/to/local/archive --revision FULL_40_CHARACTER_COMMIT_SHA --limit 153
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s test -p test_altcoin_broad_replay.py -v
```

Git reads only first-parent `spot-discovery.json` publications through the pinned
commit, with network protocols, lazy fetch and replacement objects disabled.
The output includes the pinned revision, requested limit, first and last
publication commits, count, whether the limit was reached, and whether the
repository is shallow. Missing objects are errors. A short or shallow slice
starts with empty history and cooldown, and does not establish complete archive
or population coverage. No result or archive sufficiency is presumed here.

## Membership and evidence

Every reported row, including later-unavailable assets, contributes to the
coverage accounting. IDs in the fixed `EXCLUDED_IDS` policy are excluded
regardless of outcome; this includes Bitcoin and named fiat/commodity pegs and
wrapped proxies. The exact list is emitted in every result. **It is not a
complete taxonomy**: the source lacks reliable peg/wrapper metadata. All
remaining candidates are explicitly counted as `taxonomyUnclassified`, not
certified non-pegs or altcoins. Unknown new assets or unlisted pegs can therefore
remain in the analysis; use a separately curated, independently fixed taxonomy
before making claims about a non-peg population. No asset is selected by future
returns. This protocol does not use a survivor-only cutoff list.

A decision requires a unique ID and route in that publication, a rank 1–1000,
and matching base, venue, USDT quote, pair and source. Only archived
`coingecko-okex-bulk`, `coingecko-okex-ticker`, and
`coingecko-binance-ticker` attestations with matching venue/pair formats are
accepted. The publisher's attestation is not a fresh independent exchange
verification. Candle sources must match the venue (`okx-eea-history-candles`
or `binance-klines`). Rows marked `fresh: false` or present in
`coverage.staleAssets` are rejected. Duplicate IDs, duplicate symbols reported
by the publisher and routes claimed by multiple IDs are rejected. Because the
publisher can drop a duplicate rank while retaining an affected row without
identifying it, a nonempty `coverage.duplicateIds` makes the whole
publication's rank evidence unscored (`ambiguousPublicationRank`, unknown
band). Its independently verified, unambiguous route candles still enter
history and can support later clean-ranked decisions and outcomes. IDs named
in `duplicateIds` are rejected as potentially affected; duplicate symbols and
routes remain rejected. Publisher `duplicateSymbols` covers retained rows only:
the symbol and market of a discarded ID are not exposed, so hidden collisions
with it cannot be ruled out from this publication. Accepted routes rely on
the publisher's independent ID/spot-market attestation, not a proof that every
discarded row had a distinct symbol. Missing or malformed required coverage
metadata prevents both decisions and candle use.
Rank observations must be at most one hour old at publication; mapping
attestations must be less than 72 hours old (the publisher's `MAPPING_TTL`).
These fixed limits are not tuned to outcomes. An invalid, stale or future rank
is unscored (`unavailableRank`), but does not disqualify an independently
verified candle. Asset, mapping and interval observations must not postdate
the report, and the report must not postdate the Git committer time. The
interval observation and five-minute closed bar must be
at most ten minutes old at publication; the interval cannot predate its close.
The bar must have finite positive open, close and quote volume. Each bar is
first-seen in its own publication; an identical bar first seen at an unranked
publication may become a decision at a later fresh, clean-ranked publication,
at that later publication time only. Later retained bar arrays are never used as
decision or outcome evidence. Conflicting duplicate bars are invalidated.

Bands are publication-time rank 1–100, 101–500 and 501–1000, plus unknown.
`rows` counts distinct ID entries per publication, including policy exclusions;
`previouslySeenAbsent` counts each previously observed ID absent on each later
publication and has unknown rank. `unavailableObservation`,
`ambiguousIdentity`, `unavailableHistory`, `duplicateBar` and
`conflictingBar` are coverage counts, not negatives. Rank uncertainty counts
overlap the candle-quality counts and must not be added to them. `eligible`
is the decision-time count requiring the current bar plus 12 immediately
preceding first-seen bars on the same route. If a later publication contradicts
a decision's reference or baseline bar, the already-emitted warning remains
visible but the decision's outcome is marked `conflicted` and not scored.
The eligible outcome counts distinguish `hit`, `miss`, `immature`,
`unavailable` and `conflicted`; only mature complete misses are negative.
`mature` is the sum of hits and misses; totals and each rank band expose zero
counts explicitly. The output also records the classifier commit/link and
last-publication cutoff time. Ineligible
first-seen bars also receive `unscoredOutcome_*` diagnostics: their positive
windows are listed separately, never counted as missed classifier events.
This does not reconstruct retained-history-only outcomes.

## Outcomes and event policy

For each eligible publication, a hit requires a subsequent five-minute close
at least 10% above its reference close within one hour of publication. A mature
label requires the entire horizon's expected bars, all published individually
and on the same asset/route; gaps, venue changes and insufficient cutoff are
unknown, not misses. The warning records commit, publication, rank, route,
reference candle end and close, label and first hit time. A false alarm is a
cooldown-deduplicated warning with a mature complete miss. Unavailable and
immature and conflicted warnings are reported separately.

Positive eligible windows are grouped by asset and route as connected
overlapping intervals from decision publication to their first qualifying
close, with touching intervals considered overlapping. This is a declared
proxy, not proof of distinct economic pump episodes. Each event's onset is the
earliest qualifying close among its windows; its band is that of its first
publication. A warning receives event credit only if it is itself a positive
window in the group and was published strictly before onset. The earliest
such warning is linked by commit and publication; lead is onset minus warning
publication. Otherwise the event is missed. Warnings after onset or otherwise
not credited are separately counted, not retroactively called early warnings.
Window labels overlap and are not independent; event and warning denominators
are different. An event near a slice boundary or in unobserved data may not be
measurable at all.

## Pinned archive result

The offline command above was run with
`--revision bb1820b41c3cd39ce950d868a54d957cead9a381 --limit 153`.
The [archive revision](https://github.com/Achi1984/meridian/commit/bb1820b41c3cd39ce950d868a54d957cead9a381)
contains 153 first-parent publications, from
[0e3dd6c8](https://github.com/Achi1984/meridian/commit/0e3dd6c8b7d274b7ec9095bcd107088aadc01cd8)
at 2026-12-02 06:42:52 UTC through
[7002f8fb](https://github.com/Achi1984/meridian/commit/7002f8fb68e82efca37ecd0dac3bca7ebe6ce328)
at 20:57:16 UTC. The local repository reports itself shallow; this describes
the observed slice, not proof of complete history or population coverage.
The [frozen classifier](https://github.com/Achi1984/meridian/tree/98f3b8cd3e36131eca033b3232ca37e74e6f0ea4)
is the #1929 pilot rule.

| Publication-time rank | Rows | Policy excluded | Ambiguous identity | Stale | Unavailable observation | Verified observations | Eligible |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1–100 | 10,300 | 1,339 | 103 | 0 | 4,117 | 4,741 | 3,410 |
| 101–500 | 41,200 | 206 | 1,751 | 1,737 | 37,470 | 36 | 0 |
| 501–1000 | 51,388 | 0 | 2,025 | 2,923 | 46,434 | 6 | 0 |
| Unknown | 49,627 | 750 | 1,869 | 2,233 | 42,625 | 2,150 | 0 |

The unknown-band rows include 46,909 candidates from publications with
unattributable rank ambiguity and 1,968 with unavailable rank. The 2,360
previously seen absent ID-publication counts are separate and do not belong
in the row total. Overall there are
152,515 rows, 2,295 policy exclusions and 150,220 taxonomy-unclassified
candidates. There are 6,933 verified observations, including 2,150 with
unknown rank, and 1,373 clean-ranked observations with insufficient history.
Among 3,410 eligible windows, 2,810 have complete mature negative outcomes,
175 have unavailable outcomes and 425 are immature; none is positive.
There are 147 raw matches and 98 cooldown-deduplicated warnings: 71 mature
false alarms and 27 unscored. No positive events, missed events or lead times
can be measured in these comparable windows. The earlier report of zero
eligible windows was incorrect and is superseded by this run.

The 41 overlapping historical positive windows in #1931 are retained-history
diagnostics, not established decision-time warnings or scoreable missed
events. This slice cannot establish sensitivity or validate the classifier
across the non-peg universe. No delivered warnings, paper/live fills or trading
results are inferred.

### Same-publication six-coin comparison

On the last 79 of the same publications, from
[433e09d1](https://github.com/Achi1984/meridian/commit/433e09d123d9bea056bac929f80b686bfc9dd210)
at 14:27:04 UTC through 7002f8fb, the frozen #1929 pilot reports 474
published bars, 402 eligible decisions (67 per coin), 330 mature negatives
and 72 immature outcomes. Its 12 raw matches produce eight warnings: six
mature false alarms and two immature.

Restricting the corrected broad replay to ETH, XRP, SOL, DOGE, LINK and ADA
on those identical publications, while retaining the original coverage
metadata, gives 474 verified candles, 294 eligible decisions (49 per coin),
234 mature negatives and 60 immature outcomes. There are five raw matches and
four warnings: two mature false alarms and two immature. All 20 rank-ambiguous
publications contain candles for all six; 18 fall after the 12-bar warm-up,
accounting for the 108 fewer ranked decisions. No six-coin route was claimed
by another asset in these publications. Warning differences also reflect
cooldown state: the pilot can emit warnings at rank-ambiguous publications,
whereas the broad replay cannot. Neither result has a comparable positive
event; neither measures recall.

For reproduction, extract the pinned pilot source into `/tmp` with
`git show 98f3b8cd3e36131eca033b3232ca37e74e6f0ea4:scripts/research/altcoin_early_warning.py`
and load the same 79 records through the broad replay's `archive` function.
Run the pilot `study` on the unmodified records; for the broad `study`, filter
each report's `assets` to its six IDs while retaining the original `coverage`.
The comparison above independently checked all original rows for route
collisions before filtering.
