"""Independent 2026 ALGO replay. Funding uses the settlement minute mark open."""
import gzip, hashlib, json
from decimal import Decimal as D
from datetime import datetime
from pathlib import Path
from itertools import groupby

ROOT = Path(__file__).resolve().parent.parent
def load(name):
    return json.loads((ROOT / name).read_bytes(), parse_float=D)

manifest = load('l260/manifest.json')
rates = {int(r['fundingTime']): D(r['realizedRate']) for r in load('fund40/ALGO-rates.json')}
marks = {r['t']: D(r['row'][1]) for r in load('fund40/marks.json')
         if r['symbol']=='ALGO' and r['kind']=='mark'}
fee = D('0.0007')

def books(t):
    meta = manifest[str(t)]
    raw = (ROOT / 'l260' / f'{t}.gz').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==meta['sha']
    sides = ('asks', 'bids')
    book = None
    last = -1
    before = after = None
    for ts, events in groupby(map(json.loads,gzip.decompress(raw).splitlines()), lambda x:int(x['ts'])):
        assert ts > last
        last = ts
        if after:
            assert ts == meta['follow']
            return before, after
        for e in events:
            assert e['instId']=='ALGO-USDT-SWAP'
            if e['action']=='snapshot':
                book = {s:{} for s in sides}
            else:
                assert book and e['action']=='update'
            for s in sides:
                for p,q,*_ in e[s]:
                    if D(q):
                        book[s][D(p)] = D(q)
                    else:
                        book[s].pop(D(p),None)
        if ts<t:
            before = ts,book['asks'].copy(),book['bids'].copy()
        if ts>t+1000:
            assert ts==meta['end'] and before
            after = ts,book['asks'],book['bids']
    raise ValueError('missing follow-up')

def walk(levels, lots=None, cap=None, sell=False):
    value = count = D(0)
    for p,q in sorted(levels.items(), reverse=sell):
        affordable = (cap-value*(1+fee))//(10*p*(1+fee)) if cap is not None else lots-count
        take = min(affordable,q)
        value += take*p*10
        count += take
        if take<q or count==lots:
            assert count==int(count)
            return int(count),value
    raise ValueError('insufficient depth')

def mid(b):
    ask,bid = min(b[1]),max(b[2])
    assert ask>bid
    return (ask+bid)/2

states = {}
for rec in load('proof/prev52.json'):
    stamp = datetime.fromisoformat(rec['prev_print'].split()[0].replace('Z','+00:00'))
    states[int(stamp.timestamp()*1000)] = json.loads(rec['state'],parse_float=D)
times = sorted(map(int,manifest))
assert len(times)==8 and times[::2]==sorted(states)
rows = []
for t,u in zip(times[::2],times[1::2]):
    state = states[t]
    assert state['next']+14400000==u
    cash = state['cash']
    cap = min(cash,1000)
    prior,buy = books(t)
    _,sell = books(u)
    lots,sized = walk(prior[1],cap=cap)
    assert sized*(1+fee)<=cap<walk(prior[1],lots+1)[1]*(1+fee)
    entry = walk(buy[1],lots)[1]
    exit_value = walk(sell[2],lots,sell=True)[1]
    paid = sum((marks[k]*rates[k]*lots*10 for k in rates if buy[0]<k<sell[0]),D(0))
    debit = entry*(1+fee)
    buy_extra = entry-mid(buy)*10*lots
    sell_extra = mid(sell)*10*lots-exit_value
    stressed = entry*(1+2*fee)+buy_extra
    net = exit_value*(1-fee)-debit-paid
    stress_net = exit_value*(1-2*fee)-sell_extra-stressed-paid
    rows.append(dict(t=t,prior=prior[0],buy=buy[0],sell=sell[0],cash=cash,lots=lots,
                     sized_debit=sized*(1+fee),entry=entry,debit=debit,stress_debit=stressed,
                     cash_left=cash-debit,stress_cash_left=cash-stressed,buy_extra=buy_extra,
                     exit=exit_value,sell_extra=sell_extra,funding_paid=paid,net=net,stress_net=stress_net))
print(json.dumps(dict(rows=rows,totals={k:sum(r[k] for r in rows) for k in ('net','stress_net','funding_paid')}),default=str,indent=2))
