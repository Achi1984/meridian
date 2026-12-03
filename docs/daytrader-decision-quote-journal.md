# BTC Daytrader decision quote journal

The paper Daytrader producer in `scripts/research/short_radar.py` stores a
version-1 `marketTrend.daytrader.decisionQuoteJournal`. It records the exact
two-sided BTC-USDT-SWAP book already fetched for an entry, hold, partial exit,
or final exit decision. It adds no exchange requests and does not change fills,
fees, position sizing, or realized PnL.

Each retained row contains the OKX instrument, the decision bar close
(`decisionBar`), the exchange book timestamp (`exchangeAt`), local receipt time
(`observedAt`), and the original bid and ask. `positionId` links the entry
observation and later observations for the same position; it is derived from
the instrument, signal close, and entry receipt time. Unavailable books have
`quoteStatus: "unavailable"` and an error type, with no fabricated prices.
Skipped decision bars are described by `gapBefore`. Repeated decisions on the
same bar carry `attempt` and `retryOf`; identical retained book observations
carry `duplicateObservation` and `duplicateOf`. A retry here describes a
repeated producer decision, not an additional quote request.

The journal retains the newest 512 rows. `totalRecords`, `droppedRecords`,
`duplicateObservations`, and `retries` preserve lifetime counts; the retained
rows are not a complete history after truncation. Existing Daytrader state
without a journal is migrated on its next quote decision. The migration starts
with an empty journal and does not reconstruct historical quotes or decisions.
After truncation, `retryOf` may refer to a row no longer retained; treat such a
dangling reference as a retention gap, not as evidence to reconstruct that row.

For forward replay, first select a journal row by exact `instrument` and
`decisionBar`, then use that row's exact `(exchangeAt, observedAt, bid, ask)`
tuple to join a comparison quote archive. Do not select the nearest quote or
apply a time tolerance. Use `positionId` to group the entry and subsequent
position decisions and fills; retain `decisionBar` as the decision-time key,
not as a substitute for either observed timestamp. A missing exact archive
match, an unavailable row, a gap, or a truncated journal remains missing
evidence. Never fill it with a quote observed after the decision or infer a
historical quote.
