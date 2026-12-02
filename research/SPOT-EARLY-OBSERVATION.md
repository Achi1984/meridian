# Offline spot early-observation study

This preregistered exploratory protocol is frozen before examining outcomes.
It is observation only, not a strategy, order simulator, recommendation or
evidence of profitability. No trading or bot behavior is changed.

## Frozen study design

At each archived publication, the universe is the canonical CoinGecko IDs
with an unambiguous as-of market-cap rank 101–1000 and a verified USDT spot
market. Rank and market mapping must be available by that publication. Each
asset/publication is a potential observation, including non-signals; partial
rank coverage is not assumed to be a complete universe. No current constituent
list or symbol-only identity substitution is permitted.

The fixed candidate rule is: the latest published, contiguous closed 5-minute
candle has close/open return at least 2%, quote volume at least 100,000 USDT,
and contemporaneous full depth of at least 25,000 USDT on *each* side within
1% of the midpoint. A depth snapshot must be received no later than decision
time, sourced no more than 60 seconds before it, and have an unambiguous market
identity. Unknown, stale, thin, or missing depth is never counted as a
negative signal. A missing, stale (more than 10 minutes old), unclosed,
unpublished, non-contiguous, or invalid candle is also unknown.

The independent outcome is whether any published, contiguous 5-minute close
in the next 60 minutes reaches at least 110% of the decision candle close.
The outcome does not use highs, quotes, or depth. A negative outcome requires
all 12 future candles; an observed hit remains positive only if the preceding
sequence is complete. Future bars are used only for labels, never features.
Publication and actual receipt times determine availability, not bar end alone.

Every eligible asset/publication is a window for the comparable base rate and
confusion matrix; only windows with known signal and mature, fully observable
outcome enter both denominators. Deduplicate identical asset/market/decision
timestamps. Report unknown reasons, maturity and gaps separately, as well as
true/false positives, missed outcomes, coverage, base rate, precision, recall,
and lead time from decision until the first qualifying close. Overlapping
windows are correlated and are not independent events.

## Future research boundaries

Observation, a possible long-exit candidate, a hypothetical short setup and
execution guardrails are four distinct concepts. A rally alone is not a short;
failure or reversal confirmation would need a separately frozen rule. Any
future execution study must independently verify market identity, venue
eligibility, borrow/margin, timely full-size depth, fees, latency and risk
limits. Missing/late data and gaps block conclusions; none imply a fill.
No orders, positions, PnL or simulated fills are implemented here.
