# Solana scanner archived-outcome review

**Decision: PARK.** The archived scanner evidence is not sufficient to estimate
incremental executable net edge. Keep it as descriptive research only; do not
promote a strategy or infer performance from the legacy `solana-abc` campaign
accounts. This is an offline audit; it makes no orders, runtime changes, or
risk changes.

No Solana workflow or focus-strategy file was changed. The GitHub Actions
workflow state was independently checked at review time: `solana-af-dashboard`,
`solana-paper-dashboard`, `solana-new-pools-paper`, `solana-scanner-live`, and
`solana-meme-paper-bot` were all `disabled_manually`.

## Reproduction and evidence boundary

The audit is pinned to `Achi1984/meridian` commit
`d76063eb6d9af79f39900cad65f8e7b8cd2f21ad`, the requested
`paper-dashboard-data` revision. Its first-parent history contains the
`solana-scanner-live.json` versions published from 2026-11-23 21:35:55 UTC
through 2026-12-03 19:33:32 UTC. The pinned checkout includes the resulting
snapshot history and seven legacy campaign account files. All 18 immutable
versions of those seven campaign files were checked for run-ID consistency;
only each file's pinned final version is included in the campaign totals.

When that commit is already present in the local repository object store, run:

```sh
python3 scripts/memecoin-paper/research/solana_scanner_outcomes.py \
  --repo /home/runner/work/meridian/meridian \
  --commit d76063eb6d9af79f39900cad65f8e7b8cd2f21ad
PYTHONPATH=scripts/memecoin-paper/research \
  python3 -m unittest scripts/memecoin-paper/research/test_solana_scanner_outcomes.py
```

The evaluator reads local immutable Git objects only; it does not fetch, call a
market provider, or read a mutable branch tip. A scanner snapshot is accepted
only when its schema and candidate rows are consistent and its timestamps
satisfy `asOf <= observedAt <= commit publication time`. Repeated
`(asOf, observedAt)` snapshots and repeated `(mint, asOf)` rows are
deduplicated. A mint whose first appearance has no verifiable clock is not
later treated as a fresh alert. For every first eligible alert, the output
retains the complete same-snapshot shortlist and all other eligible
comparison-candidate rows. A phase label is accepted only with a source and an
exactly matching scanner-observation timestamp; `Migrated` additionally
requires `migrationAt <= observedAt`. Later phase observations do not amend a
first-alert row. Liquidity is retained only with a source and the same exact
observation timestamp.

The existing first-sample outcome utilities cover a different publication
schema. `new_pool_watch.py` records prospective quote probes and
`newcomer_scanner.py` emits snapshots, but neither reconstructs this archived
scanner-to-outcome cohort. The evaluator is specific to that missing archive
contract.

## Prospective scanner evidence

| Measure | Observed |
|---|---:|
| Scanner snapshot revisions | 402 |
| Structurally valid snapshots | 402 |
| Clock-valid unique snapshots | 390 |
| Rejected snapshots: missing `observedAt` | 12 |
| Candidate rows (all / clock-valid snapshots) | 2,698 / 2,633 |
| Sum of published `qualified` counts (repeated snapshots, not unique alerts) | 559 |
| Distinct mints first seen | 1,551 |
| First observations with a valid clock | 1,503 |
| First observations without a valid clock | 48 |
| Mints qualified at their first clock-valid observation | 23 |
| Mints qualified at some point in the archive | 37 |
| Qualified mints excluded because their first observation was unverified | 10 |
| Distinct first eligible alerts after the clock gate | 27 |
| UTC days with first eligible alerts | 8 |
| Same-snapshot shortlist entries / other eligible comparison rows | 54 / 27 |

The 27 first eligible alerts were distributed across these UTC dates: Nov 26
(4), Nov 27 (2), Nov 28 (2), Nov 29 (4), Nov 30 (6), Dec 1 (3), Dec 2 (3), and
Dec 3 (3). Four of the 27 first eligible alerts became qualified after an
earlier clock-valid, unqualified observation; their alert times are the later
qualified observations, not backdated first sightings. “First eligible alert”
means the first valid contemporaneous snapshot with an empty `reasons` list;
it does not promote later archive data back into an earlier observation.
Comparisons are the other candidates in
that exact snapshot's qualified shortlist, not a separately randomized control
arm.

## Phase evidence and comparable denominator

The requested public-list phases are **New Pairs**, **Final Stretch**, and
**Migrated**. None can be assigned to any of the 27 first eligible alerts from
the pinned evidence:

| Phase at first alert | Contemporaneously source-backed Meridian alerts | Other visible tokens in that phase at the same time |
|---|---:|---:|
| New Pairs | 0 | Unknown |
| Final Stretch | 0 | Unknown |
| Migrated | 0 | Unknown |
| **Unknown phase** | **27** | **Unknown** |

This is missing evidence, not evidence that the first three phase groups had
zero visible tokens. The pinned scanner candidates have no phase, source-list
receipt, or migration timestamp; neither the pinned `solana-meme.json` summary
nor the 18 versions of `solana-abc-*.json` add phase evidence. The scanner
snapshot also omits its raw pool liquidity. The public New Pairs, Final
Stretch, and Migrated lists and their complete same-time membership were not
archived in `paper-dashboard-data`, so the phase denominators cannot be
reconstructed from the scanner's sample.

The 27 other eligible shortlist-candidate rows are the only contemporaneous
comparison records preserved here. All 27 have unknown phase and unknown
comparable liquidity; none is a phase- and liquidity-matched control. Across
the 27 alert rows, contemporaneous liquidity is present for **0**, unknown for
**27**; among the 27 comparison rows it is present for **0**. Thus, phase-only
list utility and the additional utility of Meridian's selection within phase
and comparable liquidity are both **not estimable**. Treating the shortlist as
the phase universe or treating unknown liquidity as zero would be invalid.

The regression test supplies a later `Migrated` receipt with a migration time
after the first alert and verifies that the first-alert phase remains unknown;
the later snapshot is not used to rewrite the first one. A source may label a
token `Migrated` only if its same-observation migration timestamp is no later
than that observation.

The scanner records rolling price-only changes and a scalar immediate
round-trip result. At first eligible alert snapshots:

| Rolling window | Positive price-only changes | Negative | Missing |
|---:|---:|---:|---:|
| 5 min | 8 | 19 | 0 |
| 10 min | 14 | 13 | 0 |
| 30 min | 12 | 15 | 0 |
| 60 min | 13 | 14 | 0 |
| 120 min | 12 | 14 | 1 |
| 180 min | 15 | 11 | 1 |
| 360 min | 11 | 7 | 9 |
| 720 min | 6 | 3 | 18 |

All 27 eligible alerts have a scalar `netResaleUsdc`, between 19.002207 and
19.376863 USDC. The scanner code requests a 20 USDC buy quote, sells the
resulting token quantity, and subtracts a 0.05 USDC fee on each side. The
published snapshot omits the raw quote amounts, quote timestamps, and acquired
token quantity. Therefore these figures only describe an immediate
point-in-time round trip; they are not an entry followed by an exit at any
forward horizon. The rolling price changes are not executable PnL.

No scanner order or position was opened: actual scanner capital deployed is
**0 USDC**. If every one of the 27 signals hypothetically received an
independent 20 USDC entry, the all-alert entry cash at risk would be at most
**541.35 USDC** (27 × 20.05 including the entry fee), with 540 USDC principal
exposed to a total loss. This is a conservative hypothetical, not observed
capital, and does not infer a maximum simultaneous position count.

## Legacy `solana-abc` campaign accounts — kept separate

The seven pinned campaign files contain 36 counterfactual account summaries.
They have 18 immutable file versions in total: 3 for run 45185444796, 5 for
45210142704, and 2 for each of the other five runs.
They are not scanner alerts, are not joined to scanner mints, and cannot
estimate scanner incremental edge. Across those account summaries there are
230 missing exit quotes and 38 open-position rows. The last archived account
cash-if-open-positions-were-worth-zero values span 770.618715–1,054.950581
USDC; account arms are parallel counterfactuals and must not be summed.

| Run ID | File versions | Missing exit quotes across arms | Open-position rows | Realized without best mint, min–max USDC | Cash if open positions worth zero, min–max USDC |
|---:|---:|---:|---:|---:|---:|
| 45185444796 | 3 | 38 | 7 | -183.117469 to 24.328139 | 770.618715 to 1,018.305018 |
| 45210142704 | 5 | 21 | 3 | -51.665776 to -21.047957 | 940.943863 to 970.201803 |
| 45433341029 | 2 | 0 | 0 | -104.401428 to -43.766005 | 910.528869 to 959.968759 |
| 45470459543 | 2 | 60 | 11 | -75.917339 to -15.195196 | 897.372911 to 990.007566 |
| 45580409598 | 2 | 15 | 3 | -69.954343 to -27.887988 | 912.401826 to 975.045586 |
| 45702565197 | 2 | 0 | 0 | -18.947902 to 34.260666 | 984.570062 to 1,054.950581 |
| 45791830345 | 2 | 96 | 14 | -38.126436 to 5.652586 | 913.231776 to 982.047036 |

Best-mint exclusion is present only as these account-level realized summaries;
it is not a scanner-cohort outcome. Missing exit quotes remain unresolved, not
zero-filled profits or losses.

## Why the archive cannot answer the edge question

The scanner records no contemporaneous buy quote receipt, exact received
quantity, timestamped subsequent sell quote at that quantity, or sell-side
quote for any fixed post-alert horizon. Consequently, it cannot reconcile
alerts to buy/sell execution at the same size, fees, horizons, and clocks.
Legacy account fills and missing quote counts concern separate strategies and
do not repair that absence. Price-only “pump” counts above do not establish an
executable round trip. Best-mint-excluded edge, conservative quote-loss bounds,
and matched incremental returns by alert day/mint are therefore
**not estimable** from this archive.

## Smallest read-only prospective design

For each new scan tick, append one immutable observation containing the exact
`asOf` and `observedAt`, first-seen mint/time key, full then-known shortlist,
and full contemporaneous eligible comparison candidates. Capture the complete
paginated membership of each public New Pairs, Final Stretch, and Migrated list
at that tick—not just shortlisted tokens—with source URL/identity, response
time, pagination/completeness status, and a content hash. Preserve explicit
phase transition or migration event times separately from capture time; a
later migration remains unknown for earlier alerts. Record contemporaneous
pool liquidity with source and observation time for every alert and visible
comparison token. Do not reconstruct missing history or replace a missing
timestamp with a later publication.
Record a Jupiter 20 USDC buy quote receipt at alert time, including raw input,
raw output quantity, fee assumption, response time, and source identity. At
predeclared 5m, 30m, 1h, 4h, and 24h horizons, request a sell quote for that
exact acquired quantity and retain the same timing and fee fields. Collect the
same quote observations for the complete contemporaneous visible universe.
Report phase-only outcomes separately from Meridian-alert versus non-alert
outcomes within each phase, same time window, and preregistered comparable
liquidity band. Keep disappeared tokens and missing quotes in the denominator,
explicitly unresolved, and publish bounds that treat an unquoted position as
worth zero; report best-mint exclusion and distinct UTC days/mints alongside
price-only changes. This is a read-only quote observation design: no orders,
account mutations, workflow changes, or risk changes.

**Recommendation (German): Parken / archivieren.** Preserve this audit as
descriptive evidence, but park any claim of incremental executable upside
until that prospective, timestamped quote cohort exists. Do not use the
legacy campaign results as substitutes.
