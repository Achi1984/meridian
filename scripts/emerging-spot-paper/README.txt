Emerging spot paper portfolio — offline synthetic and recorded replay

Run from the repository root:
  node scripts/emerging-spot-paper/run.mjs scripts/emerging-spot-paper/fixture.json > /tmp/emerging-paper-report.json
  node scripts/emerging-spot-paper/run.mjs --recorded research/data/emerging-spot-recorded/manifest.json > /tmp/emerging-paper-recorded-report.json
  node --test test/emerging-spot-paper.test.js
  node --test test/emerging-spot-paper-recorded.test.mjs

The synthetic JSON output contains an append-ordered decision/fill/observation
journal, account summaries, matched closed exits and maturity. Save the output
to retain the journal. Replaying a complete chronological fixture is
deterministic; it is not a persistent live service. The recorded mode reads
only checked-in, commit-pinned reports from
research/data/emerging-spot-recorded. It performs no network requests, order
execution, key access or production state writes. The fixture schema is a
provisional coordination fixture, NOT the #1875 feed contract. The source
label is not proof of data provenance.

Contract: events have strictly increasing UTC epoch milliseconds; signals carry
canonical asset and market IDs, firstSignalAt equal to event time, rank 1–1000,
and cohort recent_issue or older_breakout. These labels must be independently
established by the discovery feed; the engine does not infer listing dates.
The signal and quote are assumed jointly observable at the event time, with no
modeled execution delay. A market ID may map to only one asset in a replay,
avoiding duplicate use of its quoted depth within one arm.
Every signal is consumed only once even if rejected. Quotes are event-time
observations with USD bid/ask and available base-asset bidSize/askSize. Null
denotes missing data; status is active, illiquid or delisted. No ranked-universe
membership filter is applied to held assets. Submit observations for held
markets regardless of subsequent rank. All input is known only at event time;
no historical winner selection or late entry is performed.

Prespecified experiment: each policy starts with $1,000 cash, buys $100 total
including costs per eligible signal, and has a $500 entry-cost exposure cap.
An entry occurs only if ALL four arms have sufficient cash/capacity and the
same contemporaneous bid and ask have full-size depth. The 7/30/90-day arms
sell at the first full-size active bid at or after their entry-relative calendar
deadline. Trend exits after at least 7 days at the first observed full-size bid
at least 20% below the highest observed full-size bid since entry. Quotes are
sampled, not continuous; missing intervals are never inferred. Sells are
unlevered, never partial. The synthetic fixture assumes a fee of 10 bp (0.1%)
and adverse impact of 10 bp (0.1%) per side, in addition to the quoted bid/ask
spread. These are not provider or venue costs, and input bid/ask values are
gross prices, not venue-net quotes. The report's costAssumptions states this
model and both rates. Gross equity uses raw bid/ask without fees or impact;
net equity includes all modeled costs.
Amounts use floating-point arithmetic and report rounded USD, not exchange
settlement precision.

Cash remains $1,000. The BTC benchmark buys once at the first event using the
same costs and full-size BTC-USD ask, otherwise it is unavailable; it never
backfills a missing initial quote. Both portfolio and benchmark marks use
full-size liquidation bids and estimated exit costs. Last observed marks are
usable for at most 24 hours; explicit missing bids, delistings or insufficient
depth invalidate a mark immediately. Gaps make equity/return unavailable and
drawdown incomplete; sampled drawdown is not an intraday maximum. Journal
observation issues and holdings show these failures. A recent cached bid is
an indicative mark, identified by valuationType and lastBidAt, never an
executable quote. At or after a fixed holding deadline, a missing or unusable
current bid creates a pending exit with its dueAt and reason; repeated
observations update it. pendingExits in each arm shows unresolved exits, even
when an indicative mark remains available. Its reason is the latest observed
failure; the initial pending_exit journal record preserves the first reason.
The journal records observations,
pending_exit, pending_exit_update and pending_exit_resolved with the actual
fresh full-size fill and resolvedAt; the resolution's reason is the last
failure before that fill. A deadline between observations is first
reported on the next event, with its original dueAt; no events are invented.
Trend exits require an observable full-size bid to trigger and cannot be
inferred from a missing or partial bid. Closed-only winner
concentration is positive winner PnL divided by all positive closed PnL; net
excluding the best requires at least two closes. Entry-relative maturity is
elapsed time, not evidence that an exit filled; comparisons include only
jointly closed pairs and report signed trend-minus-fixed time.

The supplied two-day fictional fixture intentionally has zero matured entries
at 7, 30 and 90 days. Its results are demonstration data, not an actual
coverage report, strategy performance, or evidence of live readiness.

Forward shadow handoff
----------------------
`node scripts/emerging-spot-paper/host.mjs` is scheduled every five minutes by
`.github/workflows/emerging-spot-paper-forward.yml`. It reads the discovery
report, compressed state and content-addressed event archives from one pinned
`paper-dashboard-data` commit. It never writes scanner paths. The paper state
and read-only `emerging-spot-paper.json` status are committed together with an
expected-head check; the workflow is serialized, and publication conflicts
reload state before retrying.
Detection and journal history is stored in content-addressed compressed ledger
chunks, with only the active chunk rewritten as new records arrive. The compact
checkpoint keeps counters and open positions; missing or invalid ledger data
fails closed instead of resetting the paper history.

Each successful host publication also commits an
`emerging-spot-paper-depth-<sha256>.json.gz` recorded-replay manifest in the
same expected-head commit as the paper report and state. Its allowlisted
observations retain the event identity, verified market mapping, source and
receive times, instrument rules, fee policy and the exact normalized bid/ask
price and size levels used by the forward rules (up to 400 levels per side).
The host makes at most eight quote requests per run; each archive is limited to
1 MB compressed / 64 MB uncompressed, and the active page holds up to 256 archives
and up to 128 MB each of compressed and uncompressed data. When the next
archive exceeds a page boundary, the same commit starts a fresh page and
records its parent in depthArchivePreviousGeneration. That immutable parent
retains the complete prior page, even after its files leave the branch tip. An observation
with `status: usable` contains depth. `status: unavailable` has a stable
`reasonCode` and is never turned into synthetic levels. Inputs with levels that
fail forward quote validation are marked `unusable` and replayed as rejected
inputs. An empty
`observations` array records a successful run with no quote request. Duplicate
scanner slots are skipped; a publication conflict reloads paper state and
retries, and only the successful attempt's report and evidence are committed.

Pin the paper-dashboard-data head as REF and read emerging-spot-paper-state.json
at that commit. Follow depthArchivePreviousGeneration to prior state files,
until the oldest state has no pointer. Read pages oldest first. Within each
page, depthArchives lists its files in chronological order. Fetch each file
at its own page commit. The first archive with a usable observation contains
the first executable book. Example for one page:

  gh api "repos/Achi1984/meridian/contents/emerging-spot-paper-state.json?ref=$REF" --jq .content | base64 --decode > /tmp/emerging-spot-paper-state.json
  # Set ARCHIVE to a name from depthArchives, then:
  gh api "repos/Achi1984/meridian/contents/$ARCHIVE?ref=$REF" --jq .content | base64 --decode > "/tmp/$ARCHIVE"
  gzip -dc "/tmp/$ARCHIVE"

Recorded archives use the existing `advanceForwardPaper` rules. Replay an
ordered sequence of local archive files (including the earlier entries needed
to reconstruct positions) with:

  node scripts/emerging-spot-paper/replay-recorded.mjs /tmp/emerging-spot-paper-depth-<sha256>.json.gz [...]

The reader verifies the content-addressed filename before replay. These are
public-data paper observations only; archived depth is not an order or a fill.

Discovery event IDs and detection metadata are retained immutably. Later
market mappings are mutable enrichment, not a fill or a quote. Discovery events
do not establish listing or project age, so live forward records use
`unknown_listing_age` regardless of event type. Four paired arms use 1,000 USDC
each, a 100 USDC entry budget, and a 500 USDC exposure cap. The explicitly
versioned 20 bp per-side cost is a modeled fee only; it is not a verified OKX
fee or a venue comparison.
No USD/USDT parity conversion is made.

The discovery producer's Binance/USDT mappings, candles and ticker prices are
not used as USDC quotes. The forward host resolves each CoinGecko canonical ID
through its OKX ticker listing for USDC, cross-checks the exact public EEA SPOT
instrument, then reads source-timestamped OKX depth. Regional public
availability is not account eligibility. A missing route remains pending;
Jupiter evidence is not substituted. Stale or partial generations preserve
validated archived detections but do not count as current observations. Held
positions remain in paper state and pending exits after rank dropout; closure
requires a later actionable full-size bid.
`emerging-spot-paper.json` always reports detected,
awaiting-quote, paper-opened and pending-exit counts, including zeros, source
freshness, and the latest accepted source-timestamped quote observation. No
transaction or production trade path exists.

Read-only public smoke (does not inject a signal or publish a fill):
`python3 scripts/research/okx_eea_spot_depth.py --canonical-asset-id bonk --quote-budget 100 --assumed-taker-fee-bps 20`.
To verify a negative unmapped route, use a nonexistent CoinGecko asset ID; the
provider returns an explicit unavailable reason and the paper account is not
changed.
