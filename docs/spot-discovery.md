# Cross-chain discovery (read-only)

This is a discovery feed, not a paper engine or trading authorization. It is not
active until the workflow is merged into `main` and allowed to run. A
read-only pull-request diagnostic is not a production publication.
Issue #1875 is **not fully implemented**: scheduling and network access do not
guarantee continuous bars, independent listing dates and liquidity are not
collected, and the paired paper engine does not accept this live feed.

The five-minute `Cross-chain spot discovery` workflow reads four
CoinGecko `/coins/markets` pages (250 each, USD market-cap order). CoinGecko IDs
are the canonical asset identities, not chain contracts or exchange pairs.
Wrapped assets remain separate IDs; wrapper relationships are unverified and
same-symbol IDs are reported, never merged. Rank pages are a sequential,
non-atomic provider view. `coverage.rankCoverage.status` is complete only for
four timely successful responses of exactly 250 rows, the distinct ranks
1–1000 and valid unique IDs, with no page errors or rank/ID ambiguity.
Individual provider price timestamps are separate: stale or unknown prices
keep the aggregate snapshot partial and remain invalid for per-asset price
evidence, but do not invalidate otherwise complete rank membership.
`coverage.priceFreshness` summarizes current, stale and unknown snapshot prices.
The initial complete rank-coverage snapshot is baseline; only subsequent
complete rank-coverage snapshots can mark absence, new rank or re-entry.
Partial-only first sightings are retained but cannot establish rank membership
or absence.

For a CoinGecko ID, its ticker response must explicitly identify that ID as
the base `coin_id`, with `target_coin_id=tether`, `target=USDT`, and a
non-stale, non-anomalous ticker fetched within two hours. For a ranked asset with
a published symbol, its symbol must also match the venue base. The spot market must exist in current Binance
exchange information or OKX EEA live spot instrument metadata. OKX EEA public
candles are a fallback; a matching ticker symbol alone never identifies an asset.
Collisions are rejected, not assigned by symbol.
This is provider-attested mapping, not independent on-chain contract proof.
At most four mapping requests are made per scan. By default, on cold start and then at most once per 30 minutes, one slot may fetch CoinGecko's first OKX exchange ticker page (up to 100 rows). This path requires the canonical coin ID, `target_coin_id=tether`, `target=USDT`, OKX market identifier `okex`, non-anomalous fresh source data and matching live OKX EEA SPOT metadata. Ambiguous symbols and asset IDs are excluded. This is a market-data mapping; it does not establish account eligibility. Individual lookups retain capacity for other ranked and dropped assets. The limited candle collection tries the least recently attempted markets first, rotating ties. Mappings use a 72-hour TTL and
active exchange information checked each scan. The rotation prioritizes the
top 100 while reserving capacity for lower ranks and unresolved dropped-out
events when present. This is a bounded rotation, not a guarantee every asset is
mapped. Legacy individual mappings without base-ID evidence are excluded immediately
and revalidated within that same rotation; recovery may take multiple scans.
For matched top-100 markets, closed five-minute candles provide open, close and
quote-volume per bar; the 15-minute window requires three contiguous actual
bars. Up to 24 hours of real bars are recovered with a contiguous watermark and
explicit missing ranges; outages, time budgets and rate limits can leave gaps.

The second-page OKX mapping experiment is off unless
`SPOT_DISCOVERY_OKX_PAGE_EXPERIMENT=1` is set for the collector process.
When enabled, the existing 30-minute bulk slot alternates pages 1 and 2; it
does not add a mapping request. The bounded `okxBulkPages` state retains at
most 100 identity/base pairs per page and migrates legacy `okxBulkPage` data
into page 1. Each page keeps its own observation time; a failed refresh retains
its previous data only until that page's 72-hour expiry. Both pages participate
in collision checks, including identities outside the ranked set, and only
live OKX EEA SPOT instruments are counted. The compact public comparison is at
`coverage.observationCollection.diagnostics.okxPageExperiment.incrementalVerifiedByBand`.
Each band reports page-2 verified mappings and the incremental subset after
deduplicating against page 1 and existing verified per-coin mappings. The
deterministic fixture in `test/test_spot_observations.py` reports 1 incremental
verified mapping in each band after excluding one page-1 duplicate and one
already-mapped asset.

Do not enable the experiment in production before the separate Scout baseline
decision. For an isolated comparison, set the variable to `1` and compare
published slot diagnostics; rollback by unsetting it. The default path resumes
page-1-only behavior, retaining the first page with its original observation
time and respecting the most recent bulk request's 30-minute cooldown. Page 2
is discarded.

The candle collector processes Top-100 markets first, then observes at most one
verified, unambiguous rank-101–1000 market per scan. Existing neutral watchlist
entries and recent detections take priority. Only when no signalled lower-rank
candidate exists does the collector alternate eligible rank bands, using a
persisted cursor to rotate through verified mapped assets within each band.
`coverage.observationCollection.rank101To1000` records the
bounded-rotating-sample mode, ranked/signalled/mapped/eligible counts,
attempted/observed counts, per-scan capacity and explicit reasons such as
`no_verified_market`, `pilot_capacity`, `watch_priority`,
`band_rotation`, `ambiguous_rank_or_id` and `observation_deadline`. This pilot
does not alter signal rules or paper execution, and a rotating sample is not
continuous coverage. It uses the existing 100-second deadline and four
per-coin mapping lookups; at most one pilot market is added to candle
collection after Top-100 work.
The rolling window holds at most 288 bars per asset. `contiguousThrough` is
the end of the proven contiguous prefix; it never advances past a gap that
has aged out of the window. `historyTruncated` records an unavailable
historical range envelope, not a claim that every bar within it was missing;
it can begin before `windowStartAt` and is not silently erased as the window
advances. `agedOutMissing` retains up to the latest 32 aged-out missing or
unknown ranges; `agedOutMissingTruncated` indicates when older ranges were
omitted. Headers are bounded to the latest 1,000 IDs, so older evicted
histories cannot be reconstructed. At most 200 raw series are retained,
including assets dropped from the top 100 for up to 24 hours. A scan may use one
all-symbol ticker request per venue and collects candles for the top 100 first,
then at most one rank-101–1000 pilot market, subject to the collector's
100-second time budget. In otherwise-free scans, the pilot alternates between
mapped candidates in ranks 101–500 and 501–1000; each band retains its own
persisted candidate cursor. If only one band has mapped candidates, it remains
eligible on successive scans. A repeated five-minute publication slot cannot
consume a second pilot attempt. Recent signals and active watchlist entries
continue to override band alternation.
USDT quote amounts are **not** converted to USD. Each interval identifies its
venue and market; each constituent bar carries its quote currency and candle
source. Changing
venue or market resets the retained series rather than combining histories.
Each market lookup and
candle fetch has its own timestamp; bars older than ten minutes at report
creation are unavailable. Missing, unmatched, malformed, stale or rate-limited
data is unavailable, not zero or synthesized. A market mapping is not a
tradeability or liquidity claim.

`metrics.volume24hUsd` is CoinGecko's rolling 24-hour volume and is **never**
an interval volume. There is no independent liquidity/order-book depth feed:
`liquidityUsd` is null, and emerging candidates satisfying the other gates
are labelled `watchlist_liquidity_unknown` and neutral. The implementation makes no
liquidity claim from volume; future depth collection must budget Binance
request weight and establish its own freshness. Relative strength is the
provider's 24-hour percentage change minus Bitcoin's in the same scan, only
when both values are fresh. A complete or partial scan can retain the latest
observation for each asset per UTC provider-update day for 30 days. The ID
and rank must be unambiguous in the sampled rows, the page must be parseable,
and both page and provider observation must be fresh when published. Stale
neighbors do not invalidate a fresh BTC reference or another unique asset.
Partial-only records carry unconfirmed membership until a complete scan.
Only complete scans establish the baseline, ranked entries, re-entries and
absence; observation history and breakout signals do not imply a listing. `persistenceDays` counts observed days, not consecutive
days. `rankMovement` compares the latest observation from a prior UTC day to
the current rank; `rankMovementReferenceAt` and `rankObservedAt` expose the
actual comparison times. Renewed strength needs three observed days, improved
rank and price, and positive relative strength. Emerging additionally needs
current 24h volume above the mean of prior observed daily snapshots. Missing
inputs remain unavailable. Neither state represents an executable strategy.

There is no independently dated asset listing source in this version. `listingAt`
is null, `listingStatus` is `unknown`, and `coverage.listingReason` explains
the unavailable source. Arbitrary input claims are not accepted as listing
evidence; a new rank or a pool creation date is not a new asset listing.

## Snapshot and persistence

The public `paper-dashboard-data:spot-discovery.json` uses `schemaVersion: 1`,
`observedAt` (scan completion or null), `coverage`, `assets` and `signals`.
Coverage includes page status/count/error/timestamp, duplicate IDs and
symbols, stale IDs, distinct rank coverage, snapshot price-freshness counts,
and interval availability by rank band. Assets include
source and page times, rank, band, entry reason, metrics, interval data and
explicit availability. Public `signals` contains the newest 50; `signalCount`
is the total. The full state and all signals are **public**, including the
compressed files; never put credentials or private data in them.
`coverage.conflictManifest` is a bounded, versioned record (at most 1,000
conflicted raw rows and 16 KiB) of ID, rank and symbol collisions across the four market
pages. It includes both the retained first row and later discarded rows, plus
an explicit `complete` flag. Explicitly unranked rows and positive ranks above 1000 are recorded separately. Their named IDs and symbols are excluded from paired assessment. Completeness is false when a page or row cannot
support a full input audit; consumers must not infer missing conflicts from
retained assets. The #1946 paired sustained-momentum scorer validates this
manifest against page counts, legacy diagnostics and retained assets before
excluding only implicated rows. Missing or inconsistent proof keeps its
previous conservative global-rank handling. Other study protocols do not use
this manifest. Its eligible denominator counts real, verified archived rows;
it does not assert or estimate a hypothetical 223-row ceiling.
`spot-discovery-state.json.gz` contains a versioned state envelope and an
ordered list of `spot-discovery-events-<sha256>.json.gz` archives. Archives
hold up to 2,048 events each; the publisher reconstructs the complete ordered
history before collection and enrichment, including events whose assets have
dropped out. A changed event creates a new content-addressed archive; it does
not mutate an old one. Gzip reduces transport size, not visibility.

The publisher reads legacy `spot-discovery-state.json` unchanged, stages
archives, and atomically replaces it with the compressed state and report
(and any bar coverage), deleting the plaintext state in that final commit.
Archive-only staging commits do not change the published snapshot. Each commit
uses the expected branch head. The final commit checks that every required
archive is present and removes unreferenced archives from the current tree.
Concurrent staging may be collected by another publisher: the affected
publisher fails closed if its archives disappear and must rerun. A failed
final commit can leave staged orphans; the next successful publication cleans
them up. Repeated failures can still grow or truncate the tree and require
operator intervention. Git history continues to retain old versions.

Every staging and final commit retains the 8,000,000-byte safety limit on
base64-encoded additions, including the final deletion list. Decoded limits
are 64 MB for the state envelope (and legacy state), 16 MB per archive, and
256 MB for aggregate event history. Missing, malformed or digest-mismatched
archives and oversized input fail closed. These limits and the number of
archive reads mean growth can eventually stop publication: the publisher
fetches each distinct referenced archive through the GitHub API on each scan,
and must finish within the workflow deadline and API quotas. Asset identities,
first sightings, unconfirmed partial sightings and full events remain
unbounded in principle; no signals are pruned. Operators must provision a
different durable store before those limits are reached.
When bar coverage is available, `coverage.observationCollection.barCoverageFile`
references `spot-discovery-bars.json`. Its per-asset `missing` entries are
`[startAt, endAt]` ranges inside the retained window; `historyTruncated`
separately records the unavailable historical envelope. Missing interval fields in the
main report are unavailable, not zero. Market identity provenance is retained
on each market; event quotes are not duplicated on every asset. Coverage
separates ranked eligibility, verified markets and actual five- and fifteen-minute
observations. Bounded source counters report request failures and collection
reasons without URLs, response bodies, or credentials. A fresh diagnostic has
no persisted mapping cache, so low initial counts may reflect warm-up rather
than permanent unavailability. Publication of state, report and any bar coverage
is one expected-head Git commit using the
existing dashboard transport. Missing, corrupt, incompatible, or independently
changed prior state fails closed; concurrent unrelated branch changes are
retried, not silently allowed to overwrite newer state. The report remains
capped at 900,000 bytes; the high-coverage pilot fixture below now fits without
removing existing interval fields or changing the report schema. No silent
baseline reset occurs.

The optional observation-only sampled-history assessment is published at
`spot-discovery-first-sample.json` with the report and state in that same
expected-head commit. It uses only the regular scan's selected rank-101–500 or
rank-501–1,000 asset and the saved five-minute series; it does not request
additional market data or alter the rotating scanner. Its `observedAt` must
match the main snapshot. Under payload pressure the scanner keeps the core
publication and resets the optional observer state; details and evidence
semantics are in `docs/altcoin-early-warning.md`.

The Spot-Discovery dashboard shows the latest first-sample assessment as
observation only, not a trading instruction. A provisional candidate is not a
confirmed warning. A confirmed prior sample shows its own coin and original
publication time in Vienna. After Meridian unlocks, this optional read uses the
same public dashboard branch as the main snapshot. The GET omits credentials
and accepts at most 64,000 bytes. Missing, mismatched or stale sidecars do not invalidate the
main snapshot. The dashboard does not request the offline outcome report.

### Offline first-sample outcome report

#### GitHub Actions

After this workflow is available on the default branch, open **Actions →
First-sample outcome report → Run workflow**. Leave `revision` empty to resolve
the current `paper-dashboard-data` tip once, or enter a full lowercase
40-character commit SHA to reproduce a particular data snapshot. The job
summary is in German and uses Europe/Vienna time. Download the
`first-sample-outcomes-<run id>-<attempt>` artifact for the scorer JSON with
acquisition metadata and the Markdown summary. Artifacts are retained for 35 days.

The workflow has contents-read permission only. It acquires a bounded local
archive, with at most 153 report commits and a maximum Git history depth of
8,192; it downloads only the report, state and first-sample sidecar blobs
needed by the offline replay. If the history budget or a required blob is
unavailable, the job fails instead of reporting invented zero counts. The
summary records the data SHA, cutoff and archive boundaries. A bounded archive
can omit older screenings or their receipts, so its counts are not lifetime totals.
The scorer's `limitReached` flag counts publications it actually yielded, not
every report commit selected from history; `false` alone does not establish
complete historical coverage.

To reproduce the acquisition locally from the repository root with a
contents-read GitHub token:

```sh
set -eu
export GITHUB_REPOSITORY=Achi1984/meridian
export GH_TOKEN="$(gh auth token)"
revision=$(python3 scripts/research/first_sample_acquire.py \
  --repo /tmp/meridian-first-sample-archive \
  --revision "$DATA_SHA" --metadata /tmp/first-sample-acquisition.json)
python3 scripts/research/first_sample_outcomes.py \
  --repo /tmp/meridian-first-sample-archive --revision "$revision" --limit 153 \
  > /tmp/first-sample-outcomes.json
python3 scripts/research/first_sample_acquire.py \
  --metadata /tmp/first-sample-acquisition.json \
  --attach-to-report /tmp/first-sample-outcomes.json
python3 scripts/research/first_sample_summary.py \
  --input /tmp/first-sample-outcomes.json --output /tmp/first-sample-summary.md
```

Set `DATA_SHA` to the desired full commit SHA before running the commands.
The archive path must not already exist. Omit `--revision "$DATA_SHA"` to
resolve the current tip once, and retain the reported SHA to reproduce the
same input.
Neither path fetches venue data, publishes to the data branch, or places
orders.

#### Existing local archive

With the required `paper-dashboard-data` history already present locally, run
the outcome report against an immutable full commit SHA:

```sh
python3 scripts/research/first_sample_outcomes.py \
  --repo /path/to/local/meridian \
  --revision <full-paper-dashboard-data-commit-sha> \
  --limit 153
```

The command reads pinned local Git objects. The limit counts scanner report
commits. A screening and its receipt must come from newly published sidecars
bound to the state and report in the same commit. Later scanner reports can
supply direct closes even if the optional sidecar was omitted. The report
checks identities and rank ambiguities across the full snapshot before
retaining evidence for the screened assets.

Only receipt-verified controls and confirmed warnings enter the outcome
cohorts. The original verified close, screening time, introducing commit,
receipt check and public confirmation are recorded separately. Both hit and
miss require the twelve subsequent five-minute closes and sixty minutes from
the original publication. A hit reaches at least 110% of its reference close.
The outcome and its availability as a member of its cohort have separate
timestamps. Missing closes, unresolved receipts and overlapping windows
remain visible in the report. Windows in the same asset and route with
overlapping horizons share a group.

A later refresh can provide earlier closes from a verified same-route history.
The separate delayed research result identifies the first publication that
completes this evidence. Screening and execution times always refer to the
information available at the time. This report generates no fills or orders.

At frozen dashboard commit `baef127e86ecd57cbde3df2a613816c61b6d69cb`
(`--limit 5`), five scans produced two confirmed no-match controls in each
rank band. DASH, rank 102, had insufficient volume evidence. All four
control windows were immature, with zero verified subsequent closes at the
cutoff. The first window would mature at 05:51:45 UTC on 3 December 2026.
There were zero confirmed warnings and zero resolved outcomes. The hit rate
is undefined at this cutoff.

The synthetic 1,000-mapping fixture (including publication slot and production
coverage metadata) makes 103 requests and produces a 900,800-byte primary
report before the pilot. With the pilot it makes 104 requests: one additional
Binance candle request after the 100 Top-100 markets. The primary report
is 896,259 bytes and the bar detail is 23,997 bytes in the rotating case.
OKX pagination and provider failures are subject to the existing scan deadline
and venue limits. `coverage.observationCollection.rank101To1000.byBand.top500`
and `.top1000` report each band's `ranked`, `mapped`, `eligible`, `attempted`,
`observed`, `empty` and `reasons` fields. `empty: true` means the ranked scan
contained no members of that band; a nonempty band's `no_verified_market`
reason distinguishes unmapped rows from mapped rows held by `band_rotation`,
`pilot_capacity` or `watch_priority`. Verify published coverage directly in
`paper-dashboard-data:spot-discovery.json` at
`coverage.observationCollection.rank101To1000.byBand`. The persisted
observation state carries the next band, per-band candidate cursors and the
last attempted slot; the public `publicationSlotMs` identifies the slot whose
diagnostics were published.

If a high-coverage snapshot would exceed the limit, the public projection
omits null listing dates and null optional liquidity/relative-strength metrics.
A missing listing status then uses `observationCollection.defaultListingStatus`
when present. If more space is needed, the 5m/15m aggregates remain inline and
their exact constituent bars move to `assets[id].constituentBars[period]` in
the same-generation file named by `observationCollection.constituentBarsFile`.
The same commit publishes both documents. In a mature high-coverage fixture
with a signalled asset, 50 recorded breakouts and daily rank movement, the primary
report measures 880,793 bytes and the companion 97,626 bytes.

New/re-entry events are confirmed on complete snapshots; a prior valid partial
page observation retains its original detection time and rank through
dropouts. Established breakout events need two previous observed daily
snapshots plus fresh current rank, price, relative strength and volume; they
can be detected on a valid partial page. Each distinct event has a stable
`eventId`, immutable detection rank/time and `detectionCriteria`, and is emitted
without requiring a market or quote. Later observations can enrich it even
after rank dropout. `marketStatus`/`marketReason` and
`quoteStatus`/`quoteReason` distinguish unknown from observed; `quoteAt` is
the actual ticker or closed-candle observation time, never the detection time
by assumption. Quotes observed before detection are not attached.
Quotes are not bid/ask depth or proof of tradeability.
The persistent neutral `watchlist` holds at most 100 IDs for seven days from
their latest detection; full events remain in state. Legacy pending events
without a recorded detection rank keep that rank unknown.

### Retrospective first-sample candle follow-up

The separate **First-sample retrospective candle follow-up** workflow is
manually dispatched and accepts the same optional full `paper-dashboard-data`
commit SHA as the offline report. It regenerates and verifies that pinned
report with the existing archive/scoring helpers, then considers only due
confirmed-warning or no-match-control windows that remain `incomplete` in both
the strict result and delayed cached research. It selects at most six distinct
windows in publication order, alternating fairly between rank bands 101–500
and 501–1000.

For each selected original verified OKX-USDT spot route, the workflow makes at
most one EEA public-instrument identity request and one bounded
`market/history-candles` request (5m, 13–15 bars covering the pinned reference and outcome window); it does not search for another
market, use another venue or exchange credentials, schedule background runs, or
send orders. The existing workflow token is used only for contents-read access
to the pinned GitHub archive. The report cutoff remains the as-of boundary. Only the exact twelve
expected confirmed closed-bar timestamps at or before that cutoff can resolve a
retrospective result. Gaps, rate limits and provider failures stay unknown;
duplicates or disagreements with captured evidence are rejected as conflicts.
The scorer's strict and cached results are never rewritten. Retrospective hits
and misses are research observations, not prospective warning performance,
fills or execution evidence.

Download the `first-sample-retrospective-<run id>-<attempt>` artifact. Its JSON
contains the pinned report records, bounded raw public responses and request
provenance, fetched-at timestamps (separate from candle-close and publication
times), and the labelled offline result. The second JSON file confirms an
offline replay of the captured responses; it issues no network requests. The
German summary keeps unknowns explicit. To replay a downloaded evidence bundle
locally without network access:

```sh
python3 scripts/research/first_sample_retrospective.py \
  --replay /path/to/first-sample-retrospective.json \
  --output /tmp/first-sample-retrospective-replay.json
```

### Paired paper contract

The #1877 engine pinned at `ccba49a0bd231f6be474bdef6279e482a719ad1a`
accepts only synthetic `EMERGING_SPOT_PAPER_FIXTURE_V1` envelopes. Signals
require an asset, nonempty market, `recent_issue` or `older_breakout` cohort,
rank and `firstSignalAt` equal to the enclosing event time. Quotes require
contemporaneous USD bid/ask and full-size depth. A rejected first signal still
consumes that asset's signal; a later retry is a duplicate.

The versioned fixture in `test/fixtures/discovery-paper-contract-v1.json`
contains actual `build()` output plus a separate hypothetical synthetic
consumer control. Raw producer events cannot honestly fill unknown market or
cohort, asynchronously observed quotes, or USDT candle prices as simultaneous
USD bid/ask depth. No live adapter is enabled. Run
`node --test test/discovery-paper-contract.test.js` for the local validator;
with the pinned commit available locally, run
`VERIFY_PINNED_CONSUMER=1 node --test test/discovery-paper-contract.test.js`
to check the actual pinned engine as well.

**Public feed observation:** On 2026-12-02 at 05:25:47 UTC, all four
CoinGecko pages were unavailable (`URLError`); a direct retry reported DNS
`gaierror(-5, No address associated with hostname)`. This is a failure
observation, not evidence of live feed coverage.

**Hosted read-only probe:** [Run 46829497960](https://github.com/Achi1984/meridian/actions/runs/46829497960)
on 2026-12-02 observed 999 ranked assets, including 100 top-100 assets.
One had a verified market and both fresh intervals: OKX EEA BTC-USDT, with
three contiguous 5-minute bars from 06:45 to 07:00 UTC. Binance metadata
returned HTTP 451 and CoinGecko returned HTTP 429 during mapping; 44 ranked
assets were stale. The fresh-state probe does not publish to production and
does not establish sustained coverage. An earlier
[probe](https://github.com/Achi1984/meridian/actions/runs/46828991710) returned
zero intervals and an empty examples list.

## Running and limits

### Scout: offline recorded holding replay

With the required `paper-dashboard-data` Git history already present locally,
export without fetching or changing that checkout:

```sh
node scripts/emerging-spot-paper/export-recorded.mjs \
  --repo /path/to/local/meridian \
  --revision paper-dashboard-data \
  --start 2026-12-02T20:10:00Z \
  --end 2026-12-02T20:25:00Z \
  --output /path/outside/source/scout-bundle
node scripts/emerging-spot-paper/run.mjs --recorded /path/outside/source/scout-bundle/manifest.json
```

The output parent must already exist and the bundle must be a new or matching
export directory. The exporter resolves the revision to a SHA-1 commit and
walks its first-parent local history. Boundaries are inclusive UTC
`paper.generatedAt` times, not commit times. It includes the latest native
checkpoint at or before the first requested publication and all intervening
native runs, so the manifest's `actualWindow` and the replay's observed
window can begin **before** the requested start. These windows do not claim
coverage beyond the actual first and last reports. Discovery is pinned to each
report's source generation; native depth is taken from that paper commit,
with its original content-addressed filename and compressed bytes. Missing
checkpoints, missing blobs and broken archive continuity fail with the
specific missing evidence rather than inventing a baseline. Duplicate retries
of the same archive and report are skipped; conflicting retries fail.
Native runs may repeat the same discovery blob and slot: each distinct,
continuously linked depth archive is replayed, including runs where host
freshness changes the paper status to stale. The native archive's read time
must justify that status. A different discovery blob cannot reuse the same
slot, and non-native inputs retain the stricter no-repeat rule. Snapshots
dated after the paper run remain rejected even if the host marked them stale,
to avoid replaying future discovery evidence. The initial checkpoint can
already contain positions, detections or closed history: these are checkpoint
state, **not** pre-checkpoint depth archives, and the export does not establish
how that earlier state arose.

The exporter streams its history and manifest index and supports more than
2,048 publications, bounded by individual file sizes and a 64 MB serialized
incremental replay-state limit; it verifies each native run as it exports.
The recorded CLI processes longer bundles incrementally and can stream slot details
to a separate file with `--details-jsonl <new-file>`. The source must have all required commits and blobs
locally; shallow or partial histories may not contain the necessary prefix.
A completed export appears as a directory containing `manifest.json`. Its
`actualWindow.requestedSnapshots` and `prefixSnapshots` distinguish the
requested publications from the earlier ones needed for replay. Repeating the
same command verifies the completed bundle. After an interruption, repeat the
command with the same destination. A force-killed process can leave a temporary
sibling directory, but that directory is never used as a completed export.

Run focused tests: `node --test test/spot-discovery.test.js` (scanner,
classification, observation and publisher Python suites). The publisher suite
includes a synthetic 90-day event stress fixture and 31 sequential daily
fake-Git publications with 1,000 changing ranked assets and retained bars.
These are not live-provider or GitHub availability measurements.
For a non-publishing fresh-state diagnostic, run
`python3 scripts/research/publish_spot_discovery.py --diagnose`. Pull requests
touching the collector run the same read-only probe on a GitHub-hosted runner;
it has no dashboard credentials and does not update production state.
To run the publisher intentionally, set `GITHUB_REPOSITORY` and a `GH_TOKEN`
authorized to read/write the dashboard branch, then run
`python3 scripts/research/publish_spot_discovery.py`. This publishes to the
shared branch; do not run it as a local dry run. The collector uses only public
read endpoints, Python's standard library and `gh`; there are no new packages.
Requests are sequential, at least five seconds apart for CoinGecko and 0.25
seconds for each venue, with a 15-second timeout. Each scan requests four ranked
pages and at most four ticker mappings; 429/418 stops the relevant sweep
without retries. The workflow has a four-minute hard limit. Provider quotas,
geo-blocking, changing APIs, missing
or unranked coins and GitHub write failures can prevent or degrade coverage.
Failure of the whole job leaves the previous public snapshot intact; readers
must show its age, not treat old data as current. Nothing places orders.
