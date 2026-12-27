"""Independent, fixed operational-snapshot crosscheck. Only standard library.
ALGO timestamps describe logged job commands. WLD timestamps describe receipt
of signals or completed bars. Neither source reports executable prices.
Monthly ceilings assume one identical sample total over twelve months,
zero additional trading, no other costs. No annualisation of returns.
"""
from collections import defaultdict
from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
from statistics import median
import json


def read(path, digest, strip=False):
    data = path.read_bytes()
    if strip:
        data = data.rstrip()
    if sha256(data).hexdigest() != digest:
        raise ValueError('snapshot mismatch')
    return data.decode()


def reconcile(a, b):
    if abs(a - b) > D('0.00000001'):
        raise ValueError('cash mismatch')


def algo(base):
    manifest = read(base/'src/events.tsv', 'ff65c40a169ba028a589d703837f12e61cfdd9adcd80511be2f186ae9a060d74')
    times = read(base/'src/times.tsv', '957532c818e82b0a893ee421470c2c3472a77ba0c03c772e7217ceb1bb5f1d43')
    commands = {run: int(datetime.fromisoformat(t).timestamp()*1000)
                for run, _, t, script in map(str.split, times.splitlines())
                if script == 'scripts/reversal240/paper.py'}
    opened = {}
    for branch, _, file, pin in map(str.split, manifest.splitlines()):
        if branch != 'v12-algo-240':
            continue
        t = commands.pop(file.partition('-')[0])
        for r in json.loads(read(base/'input'/branch/'events'/file, pin, True), parse_float=D):
            if r['action'] == 'comparison':
                continue
            at = r['at']
            if r['action'] == 'entry' and at not in opened:
                opened[at] = (r, t)
                continue
            if r['action'] != 'exit' or r['exit_time'] != at + 240*60000:
                raise ValueError('unpaired ALGO event')
            e, start = opened.pop(at)
            qty = e['qty']
            reconcile(qty, r['qty'])
            cost = e['entry']*qty
            proceeds = r['price']*qty
            fee = (cost+proceeds)*D('0.0007')
            reconcile(fee, e['entry_fee']+r['exit_fee'])
            yield (start-at, t-r['exit_time']-900000, 'fixed240',
                   proceeds-cost, fee, r['funding'], r['net'])
    if opened or commands:
        raise ValueError('missing job or exit')


def wld(base):
    data = read(base/'input/wld.json', 'ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e')
    snapshot = json.loads(data, parse_float=D)
    rule = snapshot['rules']
    for r in snapshot['accounts']['baseline']['ledger']:
        direction = r['side']
        qty = D(rule['stake_usdt'])/r['entry_fill']
        impact = direction*rule['impact_per_side']
        p0, p1 = r['entry_fill']/(1+impact), r['exit_fill']/(1-impact)
        gross = qty*direction*(p1-p0)
        slip = qty*(p0+p1)*rule['impact_per_side']
        fee = qty*(r['entry_fill']+r['exit_fill'])*rule['fee_per_side']
        reconcile(gross, r['gross'])
        reconcile(slip, r['slippage'])
        reconcile(fee, r['fees'])
        yield (r['signal_observed_ms']-r['entry_ms'],
               r['exit_receipt_ms']-r['exit_bar_ms']-1800000, r['reason'],
               gross, fee+slip, r['funding_paid'], r['net'])


def summarise(records, bar):
    entry = []
    end = defaultdict(list)
    net = stress = D(0)
    for lag, delay, why, gross, costs, funding, reported in records:
        entry.append(lag)
        end[why].append(delay)
        reconcile(gross-costs-funding, reported)
        net += gross-costs-funding
        stress += gross-2*costs-funding-max(0, funding)
    return dict(n=len(entry), after_open=sum(t>0 for t in entry),
                before_close=sum(t<bar for t in entry), at_close=entry.count(bar),
                after_close=sum(t>bar for t in entry), median_entry_ms=median(entry),
                exits={k:dict(n=len(v), after_close=sum(t>0 for t in v),
                              median_after_close_ms=median(v)) for k,v in sorted(end.items())},
                net=net, stress=stress, monthly_model=net/12, monthly_stress=stress/12,
                executable_net=None, state='BLOCKED')


def verify(base=Path(__file__).resolve().parents[1]):
    return {'v12-algo-240':summarise(algo(Path(base)), 900000),
            'WLD':summarise(wld(Path(base)), 1800000)}


if __name__ == '__main__':
    print(json.dumps(verify(), default=float, indent=2))
