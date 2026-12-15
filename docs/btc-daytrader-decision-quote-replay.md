# BTC Daytrader decision-quote paired exit report

This offline forward report consumes `marketTrend.daytrader` from a saved
`short-radar.json` and uses only the exact books in its version-1
`decisionQuoteJournal`. It does not need the independent scanner to have seen
the same book. The input and full lowercase Git revision must identify the same
archived snapshot:

```sh
python3 scripts/research/btc_daytrader_decision_quote_replay.py \
  --revision <full-git-sha> \
  --input /tmp/short-radar.json \
  --output /tmp/btc-daytrader-decision-quote-report.json
```

The adapter delegates the reference/TP1 accounting to
`btc_daytrader_exit_replay.py` (the companion module from PR #1963). It joins a
closed position to its entry using the producer's `positionId`, and joins each
fill only to a unique available decision with the same position and exact
observed timestamp. Multiple fills may use one decision book. Same-bar retries
are checked in journal order and the quote evidence is limited to that
position's lifetime; later positions cannot provide future quotes to an
earlier replay. Missing, ambiguous, conflicting, future, or mismatched
evidence is excluded, not repaired with a nearest scanner quote.

The JSON report keeps reference reconciliation and coverage exclusions
separate from paired realized USDT before funding. It records unavailable
quotes, retries, duplicate observations, dropped journal rows, open positions,
and gaps. For paired trades it reports both the recorded realized PnL and the
replayed reference PnL, including their reconciliation delta. Paired outcomes
distinguish pairs that actually reached TP1,
identical timeout-only exits, and genuinely different exit paths. A missing
journal is reported as `no_journal_yet`; an open position is not counted as a
completed pair. If no closed trade exists, the report explicitly says no
completed forward trade has been recorded yet.

The existing `btc_daytrader_exit_replay.py` command and scanner-archive input
remain unchanged. The producer-driven test exercises long and short trades,
including an outage followed by a same-bar retry and multiple partial fills
from one quote. Once PRs #1963 and #1966 are merged, run the focused suite with:

```sh
python3 -m unittest discover -s scripts/research \
  -p 'test_btc_daytrader_decision_quote_replay.py'
```

The snapshot `asOf` timestamps the start of the producer scan. Decision
receipts and fills collected during that scan can follow it. Their recorded
timestamps define their order and the latest usable evidence for each exit.
An archived trade predating the decision journal has no forward entry in this
dataset. Duplicate position identities are excluded from both strategy totals.
