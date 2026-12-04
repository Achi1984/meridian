# Solana prospective observation pilot protocol

Status: preregistered before the first observation. Protocol SHA-256 is recorded
in every receipt. This pilot is independent of archived Solana workflows and
the offline scanner outcome report.

## Purpose and safety boundary

This is manual, read-only research. It may make bounded public HTTP `GET`
requests and store public source receipts. It must not access a wallet, sign,
submit or simulate an order, allocate capital, or enable a scheduler or
workflow. Quotes are observations, not fills or executable-outcome claims.

## Phase coverage gate

The required universe is the exact public membership of **New Pairs**, **Final
Stretch**, and **Migrated**, as each list was visible at the observation time.
Before accepting any alert, the operator must capture every documented page
and cursor for all three lists, its source URL and request/response times, raw
response digest, source-backed phase and liquidity, missing rows, and unique
mints. A mint's phase is the phase explicitly present in that contemporaneous
source response; later phase changes never rewrite it.

The documented DEX Screener API reference exposes token profiles and pair
snapshots; it does not document these three phase-membership lists. Its token
profile endpoint may be probed only to establish that coverage gap. It is not
an alternate universe and its results must not be sampled as a substitute.
If a documented source for all exact phase lists is not available, stop at the
coverage gate, save the bounded probe receipt and report the blocker. Do not
collect alerts, controls, or quotes from a different universe.

The repository's source inventory independently records that token profiles
are not exhaustive discovery and that the supported pair fields are snapshots,
not phase membership (`docs/strategy-lab/memecoin-paper/EVIDENCE_SOURCES.md`,
candidate discovery row; `docs/strategy-lab/memecoin-paper/source-capabilities.md`,
DexScreener row). The official API reference is
`https://docs.dexscreener.com/api/reference`.

## Pairing rule

For each mint, retain only its earliest source-timestamped Meridian alert.
Reject alerts whose source time is missing, later than local observation
time, or older than the captured source page they claim to reflect. Deduplicate
by mint; repeated runs cannot create another first alert or replace an earlier
receipt.

Process eligible alerts in `(source time, mint)` order. For each, select one
then-visible, non-alert mint from the same phase whose source-backed USD
liquidity is between one-half and twice the alert mint's liquidity. Minimize
the absolute log liquidity ratio; break ties by mint address. Do not reuse a
control. Missing phase, liquidity, or an eligible control is recorded as a
gap, never imputed.

## Quote and outcome record

After the coverage gate and pairing rule pass, record a documented public
aggregator's exact-in buy quote for **20 USDC** (20,000,000 raw USDC units).
Store the raw token quantity and source/request/observation times. At 30
minutes after the observed entry quote, record the sell quote for that exact
raw token quantity. The lifecycle labels are separate: `entry_recorded`,
`exit_due`, `exit_verified`; a missing or late exit remains missing and is
reported with its elapsed time. The 30-minute horizon is primary; any other
horizon is exploratory. Never call a quote a fill.

Do not report paired outcomes or best-mint sensitivity until there are at
least 10 complete alert/control pairs spanning at least three UTC dates. Before
that threshold, report coverage and missing evidence only.

## Manual operation and immutable receipts

Run the standalone research script manually, for example:

```sh
python3 scripts/research/solana_phase_pilot.py \
  --output research/solana-phase-pilot/receipts/solana-phase-pilot-first-observation.json
```

It makes at most one documented token-profile request, with a 10-second timeout and 1 MB response limit. The
receipt includes the pinned protocol digest, source URL, request and response
times, response status/digest or sanitized failure class, and an explicit
coverage decision. Store receipts in
`research/solana-phase-pilot/receipts/`; each has a content-derived ID.
Receipt creation is exclusive, rejects duplicate IDs, and requires observation
times to advance beyond prior receipts. Source and observation times are
recorded separately; a profile response never establishes phase membership.
No continuous scheduler is part of this protocol.
