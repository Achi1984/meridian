"""Reconcile the archived #3157 comparison only. No fetching or new windows."""
from decimal import Decimal as D
from hashlib import sha256
import json

EXPECTED = "363ded2f7b6412388d77a2da025b39f0e3d18e5bcad0a25fdfa773aa6c98fb62"


def reconcile(raw):
    if sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("not the pinned operational snapshot")
    data = json.loads(raw, parse_float=D)
    study = data["shortExitComparison"]
    primary = {p["entryBar"]: p for p in data["bots"]["Short"]["trades"]
               if p["entryBar"] >= study["start"]}
    pairs = study["pairs"]
    if len(primary) != len(pairs) or len(pairs) != 8:
        raise ValueError("pair coverage")
    deltas = []
    for p in pairs:
        t = primary.pop(p["entryBar"])
        if t["unverifiedFundingHours"] or not p["fundingComplete"] or p["remainingQty"]:
            raise ValueError("unverified pair")
        legs = p["legs"]
        if abs(sum(x["qty"] for x in legs)-p["qty"]) > D("1e-10"):
            raise ValueError("quantity mismatch")
        net = sum((t["entry"]-x["fill"])*x["qty"]-x["fees"]+x["funding"] for x in legs)
        base = (t["entry"]-t["exit"])*p["qty"]-t["fees"]["compound"]+t["funding"]["compound"]
        delta = net-base
        if abs(delta-p["pairedNetDifference"]) > D("1e-8"):
            raise ValueError("reported difference mismatch")
        deltas.append((delta, sum(x["fees"] for x in legs)-t["fees"]["compound"]))
    for extra in (0, 1):
        values = [d-extra*f for d, f in deltas]
        total = sum(values)
        rest = [total-v for v in values]
        yield extra+1, total, min(rest), max(rest)
