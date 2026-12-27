"""One fixed operational audit. All inputs local. No trading logic."""
import hashlib
import json
import sys
from pathlib import Path
from math import fsum
from snapshot import audit, blob, require, same, number, REPORT

HERE = Path(__file__).parent
H = 3600000


def ledger(r, events):
    pairs = {}
    for e in events:
        kind = e['action']
        if kind == 'comparison':
            continue
        require(kind in ('entry','exit'), 'journal type')
        group = pairs.setdefault(e['at'], {})
        require(kind not in group, 'duplicate')
        group[kind] = e
    require(r['open'] == 0 and len(pairs) == r['closed'], 'count')
    costs, flows, gross = [], [], []
    last = r['start_ms']
    for at, pair in sorted(pairs.items()):
        a, b = pair['entry'], pair['exit']
        require(last <= at < b['exit_time'] <= r['observed_ms'], 'time')
        last = b['exit_time']
        for field in ('entry','qty','entry_fee'):
            same(a[field], b[field], field)
        qty, start, end = a['qty'], a['entry'], number(b['price'])
        require(min(qty, start, end) > 0, 'size')
        fees = []
        for field, px in [('entry_fee', start), ('exit_fee', end)]:
            fee = qty * px * .0007
            same(fee, b[field], field)
            fees.append(fee)
        gross.append(qty * (end-start))
        same(gross[-1], b['gross'], 'gross')
        costs.append(fsum(fees))
        flows.append(-number(b['funding']))
        same(gross[-1]-costs[-1]+flows[-1], b['net'], 'exit net')
    same(fsum(gross)-fsum(costs)+fsum(flows), r['total_net_usdt'], 'net')
    return fsum(costs), fsum(flows)


def young(r, events):
    slots, blocked = set(), {}
    for e in events:
        if e['action'] == 'missed':
            n = e['windows']
            require(type(n) is int and 0 < n <= r['missed'], 'windows')
            for i in range(1, n+1):
                t = e['until']-i*900000
                require(r['start_ms'] <= t < e['until'] <= r['observed_ms']
                        and t not in slots and t%900000 == 0, 'slot')
                slots.add(t)
        else:
            t = e['signal']
            require(e['action']=='blocked' and e['coin']=='NIGHT' and e['reason']=='volume'
                    and r['start_ms'] <= t <= r['observed_ms'] and t not in blocked
                    and 0 < number(e['quote']) <= number(e['day']) < 10000000, 'volume')
            blocked[t] = (e['quote'], e['day'])
    require(len(slots)==r['missed'] and len(blocked)==r['blocked']
            and not slots.intersection(blocked), 'counts')
    return slots, blocked


def funding(trade, evidence, sign, mode, at):
    start, end = trade['entryBar'], trade['exitBar']
    grid = 8*H
    low, high = start//grid*grid, (end//grid+1)*grid
    require(evidence['instrument']=='BTC-USDT-SWAP' and
            high+H <= evidence['observed'] <= at, 'BTC time')
    rates = evidence['rates']
    require([t for t,v in rates]==list(range(low,high+1,grid)), 'rate grid')
    require([t for t,v in evidence['opens']]==list(range(start,end+H,H)), 'opens')
    prices = dict(evidence['opens'])
    require(all(number(v)>0 for v in prices.values()) and
            all(abs(number(v))<1 for t,v in rates), 'values')
    gaps = trade['unverifiedFundingHours']
    require(gaps and len(gaps)==len(set(gaps)) and
            all(start<t<=end and t in prices and t not in dict(rates) for t in gaps), 'gap')
    qty = trade['fees'][mode] / (.0005 * (trade['entry']+trade['exit']))
    payment = -sign*qty*fsum(prices[t]*v for t,v in rates if start<t<=end)
    same(payment, trade['funding'][mode], 'BTC funding')
    same(sign*qty*(trade['exit']-trade['entry'])-trade['fees'][mode]+payment,
         trade['net'][mode], 'BTC net')
    return len(gaps)


def run(snapshot, folder):
    at, rows, count = audit(snapshot)
    index = {r['branch']:r for r in rows}
    journals = {}
    for line in (HERE/'sources.tsv').read_text().splitlines():
        branch, commit, file, digest = line.split()
        raw = (folder/branch/'events'/file).read_bytes().rstrip()
        require(hashlib.sha256(raw).hexdigest()==digest, file)
        journals.setdefault(branch, []).extend(json.loads(raw))
    visits = []
    for r in rows:
        if r.get('family')=='single':
            fee, flow = ledger(r, journals[r['branch']])
            r.update(reported_cost_usdt=fee, reported_funding_usdt=flow,
                     notes=['Aus Einzeljournal rekonstruiert'])
            print(r['branch'],r['closed'],f'{fee:.6f}',f'{flow:+.6f}',f"{r['total_net_usdt']:+.6f}")
        elif r.get('family')=='young':
            visits.append(young(r,journals[r['branch']]))
            r['notes']=['9 NIGHT-Signale am Volumenfilter abgelehnt · 32 ausgelassene Zeitfenster']
    (left, first), (right, second) = visits
    require(first == second and len(first)==9 and len(left)==len(right)==32, 'young')
    print('Young',len(left & right),len(left | right),sum(q<100000 for q,d in first.values()),
          min(d for q,d in first.values()),max(d for q,d in first.values()))
    proof = json.loads((folder/'repair.json').read_text())['repairs']
    for side, sign in [('Short',-1),('Long',1)]:
        for mode in ('compound','fixed'):
            r = index[f'legacy-{side}-{mode}']
            digest = r['source_blob_sha']
            trades = blob(snapshot/'blobs'/digest,digest)['bots'][side]['trades']
            missing = [t for t in trades if t['unverifiedFundingHours']]
            require(len(trades)==r['closed'] and len(missing)==1, 'BTC count')
            t = missing[0]
            key = f"{side}-{t['entryBar']}-{t['exitBar']}"
            gaps = funding(t, proof[key]['evidence'], sign, mode, at)
            print(side, mode, gaps, 'hours verified')
            r['notes']=[f'{gaps} Lückenstunden geprüft · keine Zahlung darin · Original unverändert']
    return at,rows,count


if __name__=='__main__':
    from overview import render
    stamp, records, n = run(Path(sys.argv[1]),Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(render(stamp,records,n,REPORT),encoding='utf8')
