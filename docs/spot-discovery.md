# Cross-chain discovery (read-only)

This is a discovery feed, not a paper engine or trading authorization. It is not
active until the workflow is merged into `main` and allowed to run. No live
coverage or venue access has been established by this implementation.
Issue #1875 is **not fully implemented**: scheduling and network access do not
guarantee continuous bars, independent listing dates and liquidity are not
collected, and the paired paper engine does not accept this live feed.

The five-minute `Cross-chain spot discovery` workflow reads four
CoinGecko `/coins/markets` pages (250 each, USD market-cap order). CoinGecko IDs
are the canonical asset identities, not chain contracts or exchange pairs.
Wrapped assets remain separate IDs; wrapper relationships are unverified and
same-symbol IDs are reported, never merged. Rank pages are a sequential,
non-atomic provider view. Complete means four successful full pages, exactly
the distinct ranks 1–1000 and IDs, with every provider update no older than
30 minutes at publication and not in the future. Duplicate ranks/IDs, gaps,
stale data and failed pages make the whole snapshot partial. Each page has its
own observation time and error. The initial **complete** snapshot is baseline;
only subsequent complete snapshots can mark absence, new rank or re-entry.
Partial-only first sightings are retained but cannot establish rank membership
or absence.

For a CoinGecko ID, a Binance ticker response must explicitly
identify a non-stale, non-anomalous USDT spot market which also exists in
Binance exchange information. Collisions are rejected, not assigned by symbol.
This is provider-attested mapping, not independent on-chain contract proof.
Up to four mappings are refreshed per scan, with a 72-hour mapping TTL and
active exchange information checked each scan. One mapping lookup is reserved
for rotating unresolved dropped-out events when present. This is a bounded
rotation, not a guarantee every asset is mapped. For matched top-100 markets,
Binance closed five-minute klines provide open, close and
quote-volume per bar; the 15-minute window requires three contiguous actual
bars. Up to 24 hours of real bars are recovered with a contiguous watermark and
explicit missing ranges; outages, time budgets and rate limits can leave gaps.
The rolling window holds at most 288 bars per asset. `contiguousThrough` is
the end of the proven contiguous prefix; it never advances past a gap that
has aged out of the window. `historyTruncated` records an unavailable
historical range envelope, not a claim that every bar within it was missing;
it can begin before `windowStartAt` and is not silently erased as the window
advances. `agedOutMissing` retains up to the latest 32 aged-out missing or
unknown ranges; `agedOutMissingTruncated` indicates when older ranges were
omitted. Headers are bounded to the latest 1,000 IDs, so older evicted
histories cannot be reconstructed. At most 200 raw series are retained,
including assets dropped from the top 100 for up to 24 hours. A scan uses one
all-symbol Binance ticker-price request and at most
100 top-100 candle requests within the collector's 100-second time budget.
USDT quote amounts are **not** converted to USD. Each market lookup and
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
when both values are fresh. Every complete scan retains the latest observation
per UTC day for 30 days. `persistenceDays` counts observed days, not consecutive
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
symbols, stale IDs, and interval availability by rank band. Assets include
source and page times, rank, band, entry reason, metrics, interval data and
explicit availability. Public `signals` contains the newest 50; `signalCount`
is the total. Full versioned state and all signals live in the public branch
as `spot-discovery-state.json`. Never put credentials or private data in it.
While the watchlist and per-asset daily history are bounded, retained event
history, asset identities, first sightings and unconfirmed partial sightings
can grow over time. Safe archival or a retention policy is not yet implemented;
pruning them without durable tombstones can lose event and re-entry identity.
The publisher fails closed before committing if the combined base64-encoded
state, report and bar files exceed 8,000,000 bytes. Continued durable growth
can therefore eventually stop publication, leaving the previous snapshot in
place until a safe archival or storage solution is implemented.
When bar coverage is available, `coverage.observationCollection.barCoverageFile`
references `spot-discovery-bars.json`. Its per-asset `missing` entries are
`[startAt, endAt]` ranges inside the retained window; `historyTruncated`
separately records the unavailable historical envelope. Missing interval fields in the
main report are unavailable, not zero. Market identity provenance is shared
at `coverage.observationCollection.marketIdentitySource`; event quotes are not
duplicated on every asset. Publication of state, report and any bar coverage
is one expected-head Git commit using the
existing dashboard transport. Missing, corrupt, incompatible, or independently
changed prior state fails closed; concurrent unrelated branch changes are
retried, not silently allowed to overwrite newer state. A report exceeding
900,000 bytes fails publication to protect GitHub's contents API direct-read
limit. No silent baseline reset occurs.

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

## Running and limits

Run focused tests: `node --test test/spot-discovery.test.js` (scanner,
classification and observation Python suites).
To run the publisher intentionally, set `GITHUB_REPOSITORY` and a `GH_TOKEN`
authorized to read/write the dashboard branch, then run
`python3 scripts/research/publish_spot_discovery.py`. This publishes to the
shared branch; do not run it as a local dry run. The collector uses only public
read endpoints, Python's standard library and `gh`; there are no new packages.
Requests are sequential, at least five seconds apart for CoinGecko and 0.25
seconds for Binance, with a 15-second timeout. Each scan requests four ranked
pages and at most four ticker mappings; 429/418 stops the relevant sweep
without retries. The workflow has a four-minute hard limit. Provider quotas,
geo-blocking, changing APIs, missing
or unranked coins and GitHub write failures can prevent or degrade coverage.
Failure of the whole job leaves the previous public snapshot intact; readers
must show its age, not treat old data as current. Nothing places orders.
