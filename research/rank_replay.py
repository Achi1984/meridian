"""Read-only, single-slot shadow replay. Usage: python rank_replay.py JOURNAL [--forward]."""
import argparse
import json
from decimal import Decimal
from pathlib import Path

# Start after the development sample and the research decision (Vienna 15:20).
FORWARD_START = 1796998800000

def replay(episodes, rank_limit, since):
    entries = []
    for event_id, episode in episodes.items():
        decision = episode.get("entryDecision") or {}
        quote = decision.get("firstExecutableQuote") or {}
        if decision.get("status") != "paper_entry" or episode["detectedAt"] < since:
            continue
        if quote.get("at") and 0 < (decision.get("rank") or 999) <= rank_limit:
            entries.append((quote["at"], event_id, episode))
    busy_until = 0
    net = Decimal(0)
    closed = 0
    selected = []
    pending = None
    for at, event_id, episode in sorted(entries):
        if at < busy_until:
            continue
        selected.append(event_id)
        trade = episode.get("trade") or {}
        if episode.get("status") != "closed" or not trade.get("exitAt") or trade.get("netPnlUSDT") is None:
            pending = event_id
            break
        busy_until = trade["exitAt"]
        net += Decimal(str(trade["netPnlUSDT"]))
        closed += 1
    return dict(closed=closed, realizedNetUSDT=str(net), openEventId=pending, selectedEventIds=selected)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("--forward", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    journal = json.loads(args.journal.read_text(), parse_float=Decimal)
    since = FORWARD_START if args.forward else 0
    arms = {f"top{limit}": replay(journal["episodes"], limit, since) for limit in (100, 50)}
    delta = Decimal(arms["top50"]["realizedNetUSDT"]) - Decimal(arms["top100"]["realizedNetUSDT"])
    report = dict(startedAt=since, asOf=journal["asOf"], budgetPerTradeUSDT="100",
                  slotsPerVariant=1, scope="fiveSlotsOnly", feeBpsPerSide=journal["feeBpsPerSide"],
                  top50MinusTop100RealizedUSDT=str(delta), **arms)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n")
    print("### Runner comparison · realized net after costs (USDT)")
    for name, arm in arms.items():
        print(f"- {name}: {arm['realizedNetUSDT']} USDT, {arm['closed']} closed, {int(bool(arm['openEventId']))} open")
    print(f"- Top 50 minus Top 100: {delta} USDT")
