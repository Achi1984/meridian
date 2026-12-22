# V12.134 — Passive Maker repricing, paired offline shadow

Issue #2212. Additive research only. This does **not** change V12.103 Maker,
any other Paperbot, an existing workflow, the dashboard, or order access.
It is intentionally distinct from the M-LS15–18 latency and orderbook
experiments (#2167) and the MR07–10 work (#2210).

## Frozen comparison for this version

Only a **long V12.103** candidate originally rejected with `marketable`
may be studied. A is the original skip (zero *incremental opportunity*
PnL, not portfolio return). B is exactly one passive candidate at the
**original** observed best bid, never a later best bid or taker entry.
Earlier gates remain: relative-volume ≥1.5, 15m quote volume ≥100,000
USDT, 24h ≥10,000,000 USDT, spread ≤8 bp, both sides of depth ≥5,000 USDT
within the original engine distance, capacity, correlation, cash and contract
minimum. Reuse the V12.103 inspector, sizing cap and MAKER/FEE constants;
quantity is rounded down to the actual base lot. No additional capital.

A different, fresh book observed after 1,000 ms and no later than 2,000 ms
must establish that the frozen price is still passive, gates hold, and queue
at that exact price is known. Missing price level is unknown (not zero queue).
No cancellation/replacement loop, no entry after original expiry.
Only aggressive sell prints at/under the frozen bid, strictly after the
placement observation and before original expiry, can consume queue and fill.
All tape prices must be on the observed tick grid, even after modeled fill.
Observed base quantities may be fractional; only candidate fills round down
to whole candidate lots. Exact Decimal prices from the original book must
match the archived bid, ask, deepest bid and calculated limit; tolerances
apply only to derived aggregate audit metrics. Raw Decimal book levels price
queue and exit, never their float projections.
No candle-touch proxy; prints under the level do not automatically erase
queue. Accumulate observed quantity before counting whole lots. A fill
at an equal placement timestamp is ambiguous and rejected. Partial fills
retain the originally fixed exit horizon (signal + 480 minutes), not eight
hours after fill.

If a complete exit bid book is observed within 30 seconds of that frozen
horizon and the full modeled quantity is available, price the exit across
actual displayed bid depth, using taker fee. Funding is calculated on the
completed quantity strictly before each settlement, at that settlement mark.
Require a supplied complete contiguous fixed-cadence grid with previous/next
due times, all settlement rows and coverage endpoints. Missing/additional
rows, cadence changes, ambiguous coincident fills, and insufficient exit depth
produce **unvalued**, never invented zero fees/funding or a zero-valued trade.
Stress doubles the two modeled trading fees (does not double funding or
simulate an additional arbitrary slippage assumption). Book liquidity may
change before a hypothetical execution; all fills remain simulations.

## Invocation and evidence contract

    python3 scripts/maker134/study.py packet.json
    python3 -m unittest discover -s scripts/maker134 -v

Input a JSON packet or list of packets. Each contains the original immutable
V12.103 blocked event as `event` (see example archived below). Optional
only in the sense that their absence yields an unknown result:

| Field | Required information |
|---|---|
| `contract` | `instId`, `ctVal`, `tick`, base `lot`, base `minimum` observed for the same instrument |
| `decision_book` | Original book `instId`, `ctVal`, `time`, `T`, sorted positive `bids` and `asks`, sizes already in base units; exact match to the original event audit |
| `signal_close` | Original closed signal price used by Maker108 |
| `sizing` | Same `instId` and original `at`, `free_usdt` and `occupied` just before the candidate, `correlation_pass:true` from the exact decision |
| `placement_book` | Same book schema, fresh at/after the placement latency, with observed quantity at candidate price |
| `entry_tape` | `instId`, `ctVal`, `complete:true`, `start_ms` = placement time + 1 ms, `end_ms` = signal + 15m − 1 ms, ordered `trades` rows (`a` integer ID, `T` UTC ms, `p`, `q` base quantity, `m` true for sell aggressor) |
| `exit_book` | Same book schema at signal + 480m to +30s, exchange time no earlier than horizon |
| `funding` | Same `instId`, `ctVal`, `complete:true`, `start_ms` first whole-lot fill, `end_ms` exit observation; `interval_ms` 1–24 hours (integer-hour cadence), `previous_due_ms`, `next_due_ms`, complete ordered `settlements` rows with `fundingTime`, `fundingRate`, `markPrice` |

A trusted operator must acquire and pin the original event, book, sizing,
trade tape and contract/funding receipts from the same public-market
observations. The program validates their shape, identity and internal
consistency; it cannot establish the authenticity of supplied evidence
or fetch/verify completeness itself. Never supply private account data.
It does not evaluate arbitrary historical bars or optimize a threshold.
It does not maintain balances, assume simultaneous portfolio capacity,
rank outcomes, or aggregate opportunities into a tradable strategy.

## First archive replay

Read the four public blocked events from immutable
[Maker108 checkpoint 486f550](https://github.com/Achi1984/meridian/tree/486f550d365a100dac7110c41bf980b32fd6882c/events)
and wrap each as `{"event": ...}` without inventing fields. The original paper
state records 4 blocked entries. The test run yields:

- QNT twice and SKY: `blocked_other` (volume); no alternative order.
- ONDO: original limit 0.1558 vs ask 0.1554; candidate bid 0.1553 merely
  diagnostic. `unknown`, because the original aggregate audit lacks the
  contract/sizing receipt and original/placement book at the alternative
  queue price, subsequent complete tape, executable exit and funding.
  No synthetic PnL/fill is attributed to ONDO. One event cannot establish edge.

Next evidence step is a separate, prospective observation artifact with both
books and the complete trade/funding/exit receipts, before any paper variant
activation. There is intentionally no new scheduler in this change.
