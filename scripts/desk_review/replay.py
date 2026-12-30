"""Reconcile the archived #3157 comparison only. No fetching or new windows."""
from decimal import Decimal as D
from hashlib import sha256
import json

EXPECTED = "363ded2f7b6412388d77a2da025b39f0e3d18e5bcad0a25fdfa773aa6c98fb62"


def breakdown(t, p):
    """Short exit difference in USDT. Positive contributions favor the alternative."""
    if (t['entryBar'] != p['entryBar'] or t['entry'] != p['entry']
            or t['unverifiedFundingHours'] or p['unverifiedFundingHours']
            or not p['fundingComplete'] or p['remainingQty']):
        raise ValueError('unverified pair')
    legs = p['legs']
    if (not legs or p['qty'] <= 0 or any(x['qty'] <= 0 or x['fill'] <= 0 for x in legs)
            or abs(sum(x['qty'] for x in legs)-p['qty']) > D('1e-10')):
        raise ValueError('incomplete fills')
    price = sum((t['exit']-x['fill'])*x['qty'] for x in legs)
    fees = t['fees']['compound']-sum(x['fees'] for x in legs)
    funding = sum(x['funding'] for x in legs)-t['funding']['compound']
    net = sum((t['entry']-x['fill'])*x['qty']-x['fees']+x['funding'] for x in legs)
    base = (t['entry']-t['exit'])*p['qty']-t['fees']['compound']+t['funding']['compound']
    delta = net-base
    residual = delta-price-fees-funding
    if max(abs(residual), abs(delta-p['pairedNetDifference']), abs(base-t['net']['compound']),
           abs(net-p['challengerRealizedNet'])) > D('1e-8'):
        raise ValueError('journal mismatch')
    return price, fees, funding, residual, delta


def contributions(raw):
    if sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("not the pinned operational snapshot")
    data = json.loads(raw, parse_float=D)
    study = data["shortExitComparison"]
    trades = [t for t in data["bots"]["Short"]["trades"] if t["entryBar"] >= study["start"]]
    primary = {t["entryBar"]: t for t in trades}
    pairs = study["pairs"]
    if len(primary) != len(trades) or len(primary) != len(pairs) or len(pairs) != 8:
        raise ValueError("pair coverage")
    return [breakdown(primary.pop(p["entryBar"]), p) for p in pairs]


def reconcile(raw):
    yield from stress(contributions(raw))


def stress(rows):
    deltas = [(row[-1], -row[1]) for row in rows]
    for extra in (0, 1):
        values = [d-extra*f for d, f in deltas]
        total = sum(values)
        rest = [total-v for v in values]
        yield extra+1, total, min(rest), max(rest)
