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
    for at, event_id, episode in sorted(entries):
        if at < busy_until:
            continue
        trade = episode.get("trade") or {}
        if episode.get("status") != "closed" or not trade.get("exitAt") or trade.get("netPnlUSDT") is None:
            return closed, net, event_id
        busy_until = trade["exitAt"]
        net += Decimal(str(trade["netPnlUSDT"]))
        closed += 1
    return closed, net, None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("--forward", action="store_true")
    args = parser.parse_args()
    journal = json.loads(args.journal.read_text(), parse_float=Decimal)
    for limit in (100, 50):
        closed, net, pending = replay(journal["episodes"], limit, FORWARD_START if args.forward else 0)
        print(f"Top {limit}: {closed} closed, {net} USDT realized, pending={pending}")
