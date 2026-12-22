"""Offline sizing experiment for D2. Usage: python d2_cluster_paper.py meridian-forward.json

All sizes are fractions of a fixed reference equity, not the tracker's average
of six independent accounts. Compare planned entry-to-stop risk, not realized
loss (gaps, fees and funding can add losses). The cluster is a fixed proxy, not
an estimate of historical correlations. No live dependencies or orders.
"""
import datetime as dt
import json
import math
import sys
from itertools import groupby

ALT = frozenset({"SOL", "DOGE", "XRP", "AVAX"})
UNIVERSE = ALT | {"BTC", "ETH"}
RISK = 0.006
MAX_NOTIONAL = 2.0
CLUSTER_LIMIT = 2 * RISK


def _entry(event):
    coin, side = event["coin"], event["side"]
    entry, stop = event["entry"], event["stop"]
    if coin not in UNIVERSE or side not in ("long", "short"):
        raise ValueError("invalid D2 instrument or side")
    if any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0
           for x in (entry, stop)):
        raise ValueError("invalid price")
    distance = (1 - stop / entry) * (1 if side == "long" else -1)
    if not math.isfinite(distance) or distance <= 0:
        raise ValueError("stop must be on the loss side at entry")
    notional = min(MAX_NOTIONAL, RISK / distance)
    return dict(coin=coin, side=side, date=event["date"],
                baseRisk=distance * notional, baseNotional=notional)


def replay(events):
    """Replay D2 fills by UTC date. Exits at open free risk before admission.
    Intraday stops free risk only after admission. Zero-size grants stay tied
    to the control trade until it closes. No topping up previously sized trades.
    """
    active, grants = {}, []
    for day, batch in groupby(sorted(events, key=lambda e: e["date"]), key=lambda e: e["date"]):
        if dt.date.fromisoformat(day).isoformat() != day:
            raise ValueError("expected YYYY-MM-DD")
        rows = list(batch)
        if any(e["kind"] not in ("exit_at_open", "entry", "stop") for e in rows):
            raise ValueError("unknown event")
        for e in rows:
            if e["kind"] == "exit_at_open":
                if e["coin"] not in active:
                    raise ValueError("exit without entry")
                del active[e["coin"]]
        new = [_entry(e) for e in rows if e["kind"] == "entry"]
        if len(set(active) | {x["coin"] for x in new}) != len(active) + len(new):
            raise ValueError("duplicate or overlapping entries")
        for side in ("long", "short"):
            held = sum(x["risk"] for x in active.values()
                       if x["coin"] in ALT and x["side"] == side)
            demand = sum(x["baseRisk"] for x in new
                         if x["coin"] in ALT and x["side"] == side)
            remaining = CLUSTER_LIMIT - held
            if remaining < 1e-14:
                remaining = 0.0  # avoid dust grants from floating-point arithmetic
            scale = min(1.0, remaining / demand) if demand else 1.0
            for x in new:
                if x["side"] == side:
                    factor = scale if x["coin"] in ALT else 1.0
                    x.update(risk=x["baseRisk"] * factor, notional=x["baseNotional"] * factor)
                    active[x["coin"]] = x
                    grants.append(x)
        for e in rows:
            if e["kind"] == "stop":
                if e["coin"] not in active:
                    raise ValueError("stop without entry")
                del active[e["coin"]]
    return {"grants": grants, "baseActive": sorted(active),
            "cappedActive": sorted(c for c, x in active.items() if x["risk"] > 0),
            "cluster": {
        side: {key: sum(x[key] for x in active.values() if x["coin"] in ALT and x["side"] == side)
               for key in ("baseRisk", "risk")}
        for side in ("long", "short")}}


def compare(snapshot):
    """Open positions are sufficient only if no prior D2 trades have exited."""
    variant = snapshot["variants"]["D2"]
    coins = variant["coins"]
    if (set(coins) != UNIVERSE or variant.get("closedTrades") != 0
            or any(c.get("barStatus", "current") != "current" or c.get("closedTrades") != 0 or "error" in c or "open" not in c
                   for c in coins.values())):
        raise ValueError("incomplete history: replay dated D2 entries and exits instead")
    start = dt.date.fromisoformat(snapshot["forwardStart"])
    as_of = dt.datetime.fromisoformat(snapshot["asOf"].replace("Z", "+00:00"))
    if as_of.tzinfo is None:
        raise ValueError("asOf needs a timezone")
    events = []
    for coin, data in coins.items():
        p = data["open"]
        if p is not None:
            if not start <= dt.date.fromisoformat(p["since"]) <= as_of.astimezone(dt.timezone.utc).date():
                raise ValueError("entry outside observation window")
            events.append(dict(kind="entry", coin=coin, date=p["since"], side=p["side"],
                               entry=p["entry"], stop=p["stop"]))
    return {"mode": "paper_sizing_only", "asOf": snapshot["asOf"],
            "limitPerSide": CLUSTER_LIMIT, **replay(events)}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as source:
        print(json.dumps(compare(json.load(source)), indent=2, allow_nan=False))
