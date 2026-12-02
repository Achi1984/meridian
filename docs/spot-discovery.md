# Cross-chain discovery (read-only)

This is a discovery feed, not a paper engine or trading authorization. It is not
active until the workflow is merged into `main` and allowed to run. No live
coverage or venue access has been established by this implementation.
Issue #1875 is **not fully implemented**: hourly sampling does not continuously
monitor 5/15-minute bars, ranks 101–1000 lack venue mapping, and independent
liquidity is not collected. These limitations are also published in
`coverage.capabilities`. A future bounded rotating mapping cache plus separate
five-minute candle and depth scheduler is plausible but requires quota,
venue-access, mapping invalidation and recovery validation before deployment.

The hourly `Cross-chain spot discovery` workflow, at minute 17, reads four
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

For ranks 1–100 only, a CoinGecko ID's Binance ticker response must explicitly
identify a non-stale, non-anomalous USDT spot market which also exists in
Binance exchange information. Collisions are rejected, not assigned by symbol.
This is provider-attested mapping, not independent on-chain contract proof.
For matched markets, Binance closed five-minute klines provide open, close and
quote-volume per bar; the 15-minute window requires three contiguous actual
bars. USDT quote amounts are **not** converted to USD. Each market lookup and
candle fetch has its own timestamp; bars older than ten minutes at report
creation are unavailable. Missing, unmatched, malformed, stale or rate-limited
data is unavailable, not zero or synthesized. Ranks 101–1000 are candidates,
not paper-consumable signals, until a verified market and candles exist.

`metrics.volume24hUsd` is CoinGecko's rolling 24-hour volume and is **never**
an interval volume. There is no independent liquidity/order-book depth feed:
`liquidityUsd` is null, and emerging candidates satisfying the other gates
are labelled `blocked_liquidity_unavailable`. The implementation makes no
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

There is no independently dated listing source in this version. `listingAt`
is null and `listingStatus`/`coverage.listings` are `unavailable`; a new rank
is not a new listing.

## Snapshot and persistence

The public `paper-dashboard-data:spot-discovery.json` uses `schemaVersion: 1`,
`observedAt` (scan completion or null), `coverage`, `assets` and `signals`.
Coverage includes page status/count/error/timestamp, duplicate IDs and
symbols, stale IDs, and interval availability by rank band. Assets include
source and page times, rank, band, entry reason, metrics, interval data and
explicit availability. Public `signals` contains the newest 50; `signalCount`
is the total. Full versioned state and all signals live in the public branch
as `spot-discovery-state.json`. Never put credentials or private data in it.
Publication of state and report is one expected-head Git commit using the
existing dashboard transport. Missing, corrupt, incompatible, or independently
changed prior state fails closed; concurrent unrelated branch changes are
retried, not silently allowed to overwrite newer state. A report exceeding
900,000 bytes fails publication to protect GitHub's contents API direct-read
limit. No silent baseline reset occurs.

New/re-entry events without a current matched market and both fresh intervals
remain pending candidates. The signal's `detectedAt` is the complete-snapshot
detection, `firstObservedAt` is the later actual first eligible signal time,
`assetFirstObservedAt` is the earliest seen page, and `rankObservedAt` is the
time of the rank attached to the signal. Each signal retains its version,
canonical asset and matched market identity, rank and band. No null-market
signal is emitted; the full history is durable in state.

## Running and limits

Run focused tests: `python3 test/test_spot_discovery.py -v`.
To run the publisher intentionally, set `GITHUB_REPOSITORY` and a `GH_TOKEN`
authorized to read/write the dashboard branch, then run
`python3 scripts/research/publish_spot_discovery.py`. This publishes to the
shared branch; do not run it as a local dry run. The collector uses only public
read endpoints, Python's standard library and `gh`; there are no new packages.
Requests are sequential, at least five seconds apart for CoinGecko and 0.25
seconds for Binance, with a 15-second timeout; 429/418 stops the relevant
sweep without retries. A run can take many minutes and the workflow has a
45-minute hard limit. Provider quotas, geo-blocking, changing APIs, missing
or unranked coins and GitHub write failures can prevent or degrade coverage.
Failure of the whole job leaves the previous public snapshot intact; readers
must show its age, not treat old data as current. Nothing places orders.
