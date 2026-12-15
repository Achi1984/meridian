# Six-coin early-warning pilot

Replay the fixed #1926 hypothesis with a local clone containing the complete
`paper-dashboard-data` history and its `spot-discovery.json` blobs. The command
reads immutable Git publications and emits JSON on stdout.

```sh
python3 scripts/research/altcoin_early_warning.py --repo /path/to/data-clone --revision FULL_COMMIT_SHA --limit 48
python3 -m unittest discover -s test -p test_altcoin_early_warning.py
```

The six CoinGecko IDs are ethereum, solana, ripple, dogecoin, cardano and
chainlink. Eligible verified USDT spot observations have a positive open, close
and quote volume. Only first-seen five-minute bars qualify. Twelve immediately
preceding bars from the same market provide the baseline. Their maximum close
divided by their minimum close must be at most 1.03. The current quote volume
must be at least twice their median. The current close must exceed both every
baseline close and its own open and be at most 1.05 times the first baseline
close. Each coin has a 60-minute cooldown from warning publication.

The decision time is the Git committer timestamp (one-second resolution).
The outcome is a subsequent five-minute close at least 10% above the reference
close during the 60 minutes after publication. Lead time runs from publication
to the first qualifying candle close. A mature label requires the whole
horizon and all expected closes from the same market. Unknowns and immature
windows remain visible. Baseline counts include all eligible coin-windows,
including overlapping windows. Raw matches include cooldown-suppressed
matches. Each emitted episode records the exact publication and outcome.
A short archive slice starts with empty history and cooldown state. Include
the same warm-up for reproducibility. This model emits research observations.
Rank-band, order-book and sell/short hypotheses require separate evaluations.

## Prospective observation

Each successful discovery run can publish `spot-discovery-early-warning.json`
on `paper-dashboard-data` in the same commit as the main report. Match its
`observedAt` to the current report before using it. When publication sizes
approach the existing limits the core scanner takes priority and an earlier
sidecar can remain in the tree. Fetch the commit that changed the matching
sidecar to establish its publication time.

A `candidate` records a rule match and its inclusive acceptable publication
window. Until its introducing Git commit exists the candidate is provisional.
On the next scan, `previousStatus: confirmed` records the original evidence
commit, its actual availability and the closed candle. This confirmation itself
first becomes public in the commit containing the confirmation. The report
observation time and candle close describe the data, not notification delivery.
Cooldown and stale-candidate rejection use the actual Git timestamp. A missing
receipt, failed scan or cold start can reduce coverage. The sidecar only
observes; it is independent of trading signals, orders and watchlist state.

## Prospective rotating-sample assessment

The scanner can publish `spot-discovery-first-sample.json` alongside
`spot-discovery.json` and `spot-discovery-state.json.gz` in one expected-head
commit. It observes only the regular scanner's same-slot sample in ranks
101–500 or 501–1,000. It makes no extra market or quote requests and does not
change rotation, priorities or orders.

The decision uses the latest closed candle in that publication and its 12
immediately preceding, consecutive verified five-minute candles from the
same route already in that publication's state. It reuses the frozen
13-candle classifier and a bounded per-ID one-hour cooldown. The compact
`assessment` reports identity, rank evidence and band, route, bar end, and an
evidence status such as `no_sample`, `unknown_rank`, `gaps`,
`ambiguous_identity`, `cooldown`, `no_match` or `provisional`.

The current assessment uses the time of observation. The next publication
checks each evaluated observation against its originating commit.
`previousAssessment.firstAvailable` records the origin SHA, commit time and
original observation time. `receiptCheckedAtMs` is the next scanner's
observation time. The later artifact's own introducing commit determines when
that check became public. Only a `confirmed` event is a verified warning.
A `no_sample` status identifies a missing same-slot attempt marker. The
evidence text distinguishes a recorded zero attempts from a missing marker.

The receipt must meet the frozen rank, route, interval and candle freshness
limits, including strict observation-before-publication ordering. A missing
receipt for a known candidate limits only that asset for its possible
cooldown window. The observer retains contradictions between overlapping
sampled histories for the usable 13-candle horizon. A recent move from the
top 100 into a lower band can leave that asset's prior cooldown unknown.
The scanner identifies this as `unknown_prior_cooldown` until the window
expires. No top-100 classifier is run by this companion.

Read the artifact with the scanner snapshot from the same commit, matching
`observedAt`. Optional payload pressure can leave an older artifact in the
tree. The sidecar reports observations without implying paper fills, measured
returns or outcomes.

## Offline sampled-history comparison (#1933)

`scripts/research/altcoin_sampled_history.py` is an **offline research replay**,
not an active service, scanner change, venue request, order or execution. It
assesses the sampled lower-ranked asset at its publication, plus top-100
observations for comparison. The frozen classifier is copied from
`98f3b8cd3e36131eca033b3232ca37e74e6f0ea4`; its 13-bar rule and one-hour
per-ID cooldown are unchanged. Reproduce in this repository after fetching
the specified revision (no separate clone or network access during replay):

```sh
git fetch origin bb1820b41c3cd39ce950d868a54d957cead9a381
python3 scripts/research/altcoin_sampled_history.py --repo . \
  --revision bb1820b41c3cd39ce950d868a54d957cead9a381 --limit 153
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s test -p 'test_altcoin_sampled_history.py' -v
```

The JSON contains per-decision records, including failed sampled attempts,
rank, route, publication commit/time, same-commit report/state paths,
decision status and separate retrospective outcome status. The report and
compressed state must both change in that publication; state `updatedAt` and
slot must match report `observedAt` and slot. Missing, invalid, oversized
(over 64,000,000 decompressed bytes) or non-copublished state is insufficient
evidence, never an older tree's state. An unreadable or malformed report is
fatal. Git reads are offline, disable replacement objects and lazy fetch, and
require an immutable full SHA. Git committer timestamps have one-second
resolution: this replay allows **zero** future tolerance, so a report later
than that exact second is rejected even if it might have been generated within
that second. This conservative policy may undercount.

Lower ranks require the same-slot `pilotAttemptId`/`pilotAttemptSlotMs`; an
unsampled cached series cannot trigger a decision. A fresh report interval
must exactly match the last state bar and verified route. Rank evidence must
be at most one hour old, the market attestation less than 72 hours old, and
the interval and close no more than ten minutes old. IDs, symbols and routes
must be unambiguous. Any duplicate-ID/rank indication or duplicate rank in
the retained report makes publication rank unknown. Duplicate symbols and
routes are disqualified. As in #1932, the publisher's attestation is not an
independent exchange verification, and the emitted fixed exclusions are not
a complete stablecoin/wrapper taxonomy.

Only the latest bar and its 12 consecutive, positive-volume predecessors on
the same route are classified at the Git publication time. Historical zero
volume outside this window is allowed, but duplicate, unordered or future
state bars are rejected. A later cache cannot create an earlier decision.
Already observed bars are deduplicated; older out-of-order observations do
not become decisions. Contradictions found in later retained histories are
tracked without changing earlier decisions; affected outcome labels become
conflicted, and a known conflicting baseline cannot support a new decision.
An identical unranked bar may be considered at a later fresh ranked
publication, but only at that later time.

A mature one-hour outcome requires every subsequent expected five-minute bar
to have its own **strictly later** publication of the same ID and route;
the current report candle can settle an earlier decision even if the later report has no new sampling attempt or copublished state. Retained later backfills do not count. The cutoff is the last data publication,
not wall-clock. Hits are closes at least 10% above the reference; gaps, route
changes, conflicts and immature horizons are unknown, not misses. Positive
eligible windows are grouped by their full publication-to-one-hour horizons,
with touching horizons grouped together; scoreable missed events require an
eligible decision. Positive windows without decision
evidence are reported separately. Event records include both bar-time lead
and evidence-availability lead, with the hit bar and its later publication
commit/time: the bar close is not asserted to have been publicly observed at
its close. A warning is an observation, not an order.

### Pinned results

The run above used 153 first-parent publications, from
`0e3dd6c8b7d274b7ec9095bcd107088aadc01cd8` through
`7002f8fb68e82efca37ecd0dac3bca7ebe6ce328`. The local repository was
shallow and the limit was reached; the replay starts with empty dedupe and
cooldown, so this is not complete historical or population coverage. Compare
only identical input ranges and warm-up. `rawMatches - warnings` counts
cooldown-suppressed matches.

| Method / rank | Eligible | Raw matches | Warnings | Mature misses | Unknown outcomes | Scoreable missed events | Observed lead |
|---|---:|---:|---:|---:|---:|---:|---|
| #1932 publication-only 1–100 | 3,410 | 147 | 98 | 2,810 | 600 | 0 | none |
| #1932 publication-only 101–1,000 | 0 | 0 | 0 | 0 | 0 | 0 | none |
| Same-commit history 1–100 | 4,282 | 172 | 111 | 3,147 | 1,135 | 0 | none |
| Same-commit history 101–500 | 3 | 0 | 0 | 0 | 3 | 0 | none |
| Same-commit history 501–1,000 | 4 | 0 | 0 | 0 | 4 | 0 | none |

The JSON exposes the combined 101–1,000 row in `rankBands` and its disjoint
breakdown in `lowerRankBands`. The latter contains the same counts, including
coverage and outcome categories, for ranks 101–500 and 501–1,000. The seven
eligible observations cover six IDs. World Liberty Financial, Celestia and
Fetch.ai appear in the first lower band; Momentum, Sahara AI (twice) and
GRVT appear in the second.

For same-commit history, the top-band unknown outcomes comprise 710
unavailable and 425 immature; the lower band has one unavailable and six
immature. Top-band warnings include 78 mature false alarms and 33 unscored;
the lower band has none. Five lower-band samples have insufficient
13-bar decision evidence (two unavailable and three immature outcomes).
The unknown-rank band has 49,861 taxonomy-unclassified rows and 2,140
verified observations; its separately unscored outcomes include 1,434 mature
misses, 606 unavailable and 100 immature, and no positive windows.
Of 153 publications, 20 contain a same-slot sampling-attempt marker. The
remaining 133 provide no matching marker, so their actual attempts cannot
be established here. Of the 20 identified attempts, seven lack attributable
rank, one lacks a verified current observation or route, and five lack a
usable 13-bar classifier history. The remaining seven are eligible.
Among rows passing state and identity checks, 83,117 lower-band rows and
38,835 unknown-band rows with recorded ranks above 100 were not sampled.
These counts are included in insufficient-evidence counts, not additional
negatives; unsampled rows need not contain a candle.
Coverage rows are not independent events. None of these unknowns is a
scoreable missed event. No eligible positive event or lead can be inferred.

The #1932 baseline is PR #1932 head
`14f2b4b1d52558c87f390e6a46c4948b24fa02c4`, same 153-publication archive:
its lower bands are combined here. Its publication-only baseline reconstructs
the 12 predecessors from individually published bars; this experiment uses
the same-publication state for those predecessors and explicitly requires
later independent report bars for outcomes. It also checks duplicate ranks
directly and checks cached historical contradictions, so eligibility, outcome
coverage and row-band assignments are not interchangeable. The #1932 unknown
band had 49,627 rows and 2,150 verified observations; it had no eligible
decisions. Neither comparison establishes recall or profitability.

`study()` accepts an oldest-first iterable for reproducible offline use, but
is a batch API: it waits for later evidence and reports retrospective
conflicts. A persistent incremental API would need separately designed
durable publication receipts, deduplication/cooldown and pending-outcome
state, plus immutable prior decisions; it is not necessary for this offline
comparison and has not been integrated into any production workflow.

### Sustained-momentum challenger (#1945)

`scripts/research/altcoin_sustained_momentum.py` runs a second, read-only
paired replay against the frozen classifier above. It uses only top-100 rows
with a valid same-commit report/state, rank and 13 consecutive verified
five-minute bars. Both arms use the intersection of those rows and verified
BTC/USDT closes on the same exchange at both exact endpoints of the 30-minute return. Intermediate BTC bars are optional.
Missing or unsynchronized BTC is unknown, never a challenger negative. The
original classifier and its implementation are unchanged.

The one challenger is frozen as follows: at least four of the last six close
transitions are positive; the close-to-close return over six transitions is
2% through 6%, inclusive; that return exceeds synchronized BTC/USDT by at
least one percentage point; and the median quote volume of the current and
previous two bars is at least 1.3 times the median of the nine most recent
positive-volume bars in the preceding ten bars. A row is eligible for both
arms only when both classifiers can be evaluated. Each arm has an independent
60-minute per-ID cooldown. Earliest alert time is the Git publication time.
Touching or overlapping positive one-hour windows for the same ID and route
form one event.

Outcomes require later independently published bars for every expected
five-minute close in the one-hour window. A hit is a subsequent close at least
10% above the alert-row close; a complete mature window without a hit is a
miss. Incomplete, conflicted, or immature follow-through remains unknown.
Warnings and outcomes are historical observations, not delivered alerts,
fills, orders, or PnL.

The fixed peg/wrapper ID exclusions are not a complete taxonomy proving that
all remaining rows are non-pegs. The result marks this limitation and lists
every top-100 row as eligible, unknown, or excluded. `algorand` is explicitly
excluded from both independent-validation arms as the known development
example; its retrospective coverage is not an alert or validation result.
Same-commit state is historical publication evidence, not proof of
prospective operation. Only publications strictly after the freeze can enter the offline temporal holdout. Each arm starts a fresh cooldown there. Its denominator and mature outcomes are reported separately. The freeze is the
rule's publication timestamp, `2026-12-03T10:13:35Z`.

Reproduce the checked-in run after fetching the pinned data revision:

```sh
git fetch --no-tags origin paper-dashboard-data
python3 scripts/research/altcoin_sustained_momentum.py --repo . \
  --revision 28a27f775ae852da20e541644886c4f4dea9284b --limit 153 \
  | gzip -n -9c > research/results/altcoin-sustained-momentum-20261203.json.gz
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s test \
  -p 'test_altcoin_sustained_momentum.py' -v
```

The pinned range contains 153 actual Git publications and 15,300 reported
top-100 rows, ending before the rule's publication time. None has usable
synchronized BTC/USDT history, so both paired arms have a denominator of zero;
there are no qualifying paired rows or alerts. As a separately labeled,
non-comparable baseline diagnostic, the frozen classifier has 4,480 eligible
top-100 rows after excluding ALGO, 104 raw matches, 75 warnings, 53 false
alarms, 3,683 mature misses, and 797 unknown outcomes. This diagnostic lacks
the challenger's BTC eligibility requirement and must not be interpreted as a
head-to-head result. All 153 publications precede the rule publication, so
this run has no prospective-validation observations. These are coverage
limitations, not evidence that either rule misses or underperforms. The full per-row decisions, exclusions and archive pins are in
[`research/results/altcoin-sustained-momentum-20261203.json.gz`](../research/results/altcoin-sustained-momentum-20261203.json.gz).
Use `gzip -dc` to read the file, or add `--summary` to the CLI to produce a compact report.

#### GitHub Actions report for Scout

On the default branch, open **Actions → Top-100 breakout vs sustained-momentum
comparison → Run workflow**. Leave `revision` empty to resolve the current
`paper-dashboard-data` tip once, or provide a full lowercase 40-character
commit SHA to reproduce a pinned snapshot. The workflow runs the focused
regressions, downloads only the bounded public report/state objects, and
executes the same offline scorer without editing its JSON output. The German
job summary shows Vienna timestamps and only the independent post-freeze
cohort; ALGO and the historical unpaired diagnostic are not counted as
independent evidence. It also distinguishes raw matches, cooldown warnings,
mature outcomes and unknown outcomes, and flags missing BTC coverage and
undefined hit rates.

Download the run-scoped `top100-sustained-momentum-<run id>-<attempt>` artifact
for the machine-readable scorer JSON and Markdown summary (retained for 35
days). This workflow is manual only, has `contents: read` permission, and makes
no market-data requests or order calls. For local output generation after
acquiring the bounded archive using `--paired-comparison` with
[`first_sample_acquire.py`](../scripts/research/first_sample_acquire.py), run:

```sh
python3 scripts/research/altcoin_sustained_momentum.py \
  --repo /path/to/bounded-archive --revision <full-data-commit-sha> --limit 153 \
  > /tmp/top100-sustained-momentum-comparison.json
python3 scripts/research/altcoin_sustained_momentum_summary.py \
  --input /tmp/top100-sustained-momentum-comparison.json \
  --output /tmp/top100-sustained-momentum-summary.md
```
