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
band). An unrelated verified candle in that publication can still supply price and
volume history or a future outcome for a decision with known rank. Each listed
duplicate ID, stale asset, duplicate symbol or conflicting route is excluded.
Missing or malformed coverage metadata excludes all candles in the publication.
Rank observations must be at most one hour old at publication; mapping
attestations must be less than 72 hours old (the publisher's `MAPPING_TTL`).
These fixed limits are not tuned to outcomes. Asset, rank, mapping and interval
observations must not postdate the report, and the report must not postdate the
Git committer time. The interval observation and five-minute closed bar must be
at most ten minutes old at publication; the interval cannot predate its close.
The bar must have finite positive open, close and quote volume. Each bar is
first-seen in its own publication; later retained bar arrays are never used as
decision or outcome evidence. Conflicting duplicate bars are invalidated.

Bands are publication-time rank 1–100, 101–500 and 501–1000, plus unknown.
`rows` counts distinct ID entries per publication, including policy exclusions;
`previouslySeenAbsent` counts each previously observed ID absent on each later
publication and has unknown rank. `unavailableObservation`,
`ambiguousIdentity`, `unavailableHistory`, `duplicateBar` and
`conflictingBar` are separate coverage counts, not negatives. `eligible`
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
| 1–100 | 10,500 | 1,365 | 105 | 0 | 4,289 | 4,741 | 3,410 |
| 101–500 | 42,000 | 210 | 1,785 | 1,770 | 38,199 | 36 | 0 |
| 501–1000 | 52,386 | 0 | 2,063 | 2,979 | 47,338 | 6 | 0 |
| Unknown | 47,629 | 720 | 1,795 | 2,144 | 40,820 | 0 | 0 |

The unknown-band rows include 46,909 candidates from publications with
unattributable rank ambiguity; 2,360 previously seen absent ID-publication
counts are separate and do not belong in the row total. Overall there are
152,515 rows, 2,295 policy exclusions and 150,220 taxonomy-unclassified
candidates. Of the unranked candidates, 2,150 supplied independently verified
history-only candles. The 4,783 verified ranked observations yielded 3,410 eligible
decision windows, all in the top 100. Of these, 2,810 had complete one-hour
outcomes, all below the +10% threshold. Another 175 lacked complete future
prices and 425 had an immature horizon. The 147 raw pattern matches yielded
98 warnings after cooldown, of which 71 were mature false alarms and 27
could not be scored. With zero scoreable positive events, sensitivity is
undefined. The 1,373 ranked observations lacking classifier history had
495 mature negative diagnostic outcomes, 816 unavailable and 62 immature.

As a positive control, the six #1929 identities yielded 486 eligible ranked
windows on the same 153 publications, with 426 mature misses, 60 immature
and 18 raw matches. On the last 79 publications, 474 individually verified
candles across these six assets produced 294 eligible decisions at clear
ranks, including 234 mature misses and five raw matches. The original
fixed-universe pilot counts decisions independently of publication-wide rank
ambiguity and finds 402 eligible windows on these 79 publications.

The separate retained-price diagnostic in #1931 found 41 overlapping +10%
windows across four assets. Their historical close paths alone supply no
publication-time classifier evidence. Missing decision or outcome history
prevents assigning those windows to scored warnings or missed events.
