# V12.136 · Independent observation of passive repricing

Run from the repository root in an isolated workspace with public market access.

    python3 scripts/maker136/observe.py --state ledger/maker136.json --out result/maker136.json
    python3 -m unittest discover -s scripts/maker136 -v

A missing input starts an independent control engine. Preserve its output as
the next input. Production accounts, orders and their archives are never used
or modified. The control engine reproduces V12.103 rules using separately
sampled OKX data. Sampling times, opportunity selection, available capital and
outcomes can differ from V12.103. These receipts cannot establish the result of
a historical trade. No promotion or order execution.

* Run every quarter hour, ideally shortly before a boundary. The observer may
  wait up to three minutes for the next cutoff, reads due exit books first and
  waits for 30 seconds after bar close before collecting confirmed candles.
  Missing the exit window leaves a fill unvalued. No later book substitutes.
* The state retains 90 days of rejection summaries, the control checkpoint,
  cumulative missed cutoffs and current market coverage. Each signal and coin
  enters once. Other rejection reasons are retained with null alternative PnL.
* Only a marketable rejection can produce one repriced bid. A second book
  after 1–2 seconds must satisfy V12.134. Record complete public trade tape
  after expiry, then recheck its digest before final valuation. The frozen
  exit is 480 minutes after the signal, with a 30-second collection window.
  Waiting rows remain unpriced. A terminal no_fill requires complete tape.
* Require observed realized settlements bracketing the holding period, a
  consistent grid and matching realized rates from feed108. The settlement
  minute opening mark is a **proxy**. Funding coverage can lag the exit by
  one full interval. Incomplete evidence times out 24 hours after the exit.
* Net compares a modeled fill against skipping that single opportunity.
  It includes entry and exit fees, displayed bid depth and signed funding.
  Stress doubles only trading fees. PnL is not a portfolio return. No capital
  is reserved between alternative opportunities. Never mix with original
  trades or treat missing data as a zero-cost result.
* Keep maker136-evidence.json.gz as a per-run artifact. It contains normalized
  decision inputs, observed book samples and settlement evidence. The state
  pins the uncompressed canonical JSON hash. Archive retention limits replay.
  Unknown, pending and unvalued opportunities must stay in coverage counts.
* The contract must remain verifiable and identical on every observed pending
  tick, including after exit while awaiting settlements. A mismatch or missing
  contract is terminal. A failed candle panel preserves earlier exit evidence
  and the previous cutoff, with panel_error until a successful refresh.
  Valued fills report exit_ms (observed receipt UTC ms) and exit_notional_usdt
  for independent reconciliation.
