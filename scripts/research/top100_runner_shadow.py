"""Prospective five-minute entry filter conditional on the Top-100 runner's fills.

The matched shadow uses the same net exits and assigns zero to skipped fills.
Freed cash and position slots are not reinvested. Evaluation is fixed at the
eight-week cutoff: the first 40 opportunities in entry order must all have
closed by then. Holding duration cannot select the sample.
"""
from fractions import Fraction

from okx_eea_spot_depth import display


def update_shadow(state, now):
    if "timingShadow" not in state:
        state["timingShadow"] = dict(
            startedAt=now, cutoffAt=now+8*7*86400000, maxDelayMs=300000, requiredPairs=40,
            rule="accept baseline fills within five minutes of detection; otherwise hold cash",
            scope="conditional paired opportunities; no capital reallocation",
            criterion="positive mean shadow-minus-paper net USDT over first 40 entries; "
                      "all must close before eight-week cutoff")
    study = state["timingShadow"]
    start, cutoff = study["startedAt"], study["cutoffAt"]
    trades = {trade["eventId"]: trade for trade in (*state["positions"].values(), *state["closed"])}
    entries = []
    missing = 0
    for event_id, decision in state["decisions"].items():
        if decision.get("status") != "paper_entry" or not start <= decision["detectedAt"] < cutoff:
            continue
        trade = trades.get(event_id)
        if trade is None or type(trade.get("entryAt")) is not int:
            missing += 1
            continue
        at = trade["entryAt"]
        if at >= cutoff:
            continue
        if at < decision["detectedAt"]:
            missing += 1
            continue
        delay = at - decision["detectedAt"]
        entries.append((at, event_id, delay, trade))
    rows = []
    complete = []
    for _, event_id, delay, trade in sorted(entries)[:study["requiredPairs"]]:
        included = delay <= study["maxDelayMs"]
        closed = (type(trade.get("exitAt")) is int and
                  trade["entryAt"] <= trade["exitAt"] < cutoff and
                  trade.get("netPnlUSDT") is not None)
        rows.append(dict(eventId=event_id, delayMs=delay, wouldEnter=included,
                         closedByCutoff=closed))
        if closed:
            complete.append((included, trade))
    report = dict(pairs=rows, baselineFillsInWindow=len(entries), missingFills=missing,
                  accepted=sum(row["wouldEnter"] for row in rows), skipped=sum(not row["wouldEnter"]
                  for row in rows), completedPairs=len(complete), status="collecting")
    if now >= cutoff:
        report["status"] = "insufficient_evidence"
        if len(complete) == study["requiredPairs"] and missing == 0:
            delta = -sum((Fraction(trade["netPnlUSDT"]) for included, trade in complete
                          if not included), Fraction(0))
            mean = delta / study["requiredPairs"]
            report.update(status="evaluated", criterionMet=mean > 0,
                          meanPairedDeltaNetUSDT=("-" if mean < 0 else "")+display(abs(mean)))
    study["report"] = report
    return study
