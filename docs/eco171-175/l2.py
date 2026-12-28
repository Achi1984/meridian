"""Offline cross-check. Modelled L2 notionals, not exchange fills. Run from archive root."""
import csv
import json
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime
from zoneinfo import ZoneInfo

def vienna(ms):
    return datetime.fromtimestamp(ms/1000, ZoneInfo('Europe/Vienna')).isoformat()

def read(file):
    rows = {}
    with open(file, newline='') as f:
        for r in csv.DictReader(f):
            m,n = int(r['minutes']),int(r['n'])
            if m in (120,240):
                assert (m,n) not in rows
                rows[m,n]=r
    return rows

original, fills = read('ALGO165.csv'), read('ALGO170.csv')
assert original.keys()==fills.keys()
rates={int(r['fundingTime']):D(r['realizedRate']) for r in json.loads(Path('fund40/ALGO-rates.json').read_text()) if r['instId']=='ALGO-USDT-SWAP'}
marks={int(r['t']):D(r['row'][1]) for r in json.loads(Path('fund40/marks.json').read_text()) if r['symbol']=='ALGO' and r['kind']=='mark' and r['row'][-1]=='1'}
legs={}
missing=[]
fee=D('0.0007')
step=28800000
for (m,n), f in fills.items():
    orig=original[m,n]
    start=int(orig['entry_ms'])
    assert D(orig['net'])==D(f['paper'])
    if f['status']=='missing':
        missing.append(dict(minutes=m,signal=vienna(start)))
        continue
    assert f['status']=='paired' and (m,start) not in legs
    a,b=int(f['entry_ms']),int(f['exit_ms'])
    assert start<=int(orig['entry_log'])<=a<b and int(orig['exit_log'])<=b
    debit=D(f['buy'])*(1+fee)
    credit=D(f['sell'])*(1-fee)
    assert debit==D(f['entry_debit'])
    fund={t:rates[t]*marks[t]*10*int(f['lots']) for t in range((a//step+1)*step,b+1,step)}
    net=credit-debit-sum(fund.values())
    assert sum(fund.values())==D(f['funding']) and net==D(f['net'])
    legs[m,start]=dict(a=a,b=b,fund=fund,net=net,debit=debit,credit=credit)

def aggregate(keys):
    events=[]
    for k in keys:
        r=legs[k]
        events.extend([(r['a'],2,k,-r['debit']),(r['b'],1,k,r['credit'])])
        events.extend((t,0,k,-v) for t,v in r['fund'].items())
    cash=peak=need=overlap=peakfund=0
    prev=0
    active={}
    for t,kind,k,change in sorted(events):
        if len(active)==2:
            overlap+=t-prev
        prev=t
        cash+=change
        need=max(need,-cash)
        if kind==2:
            active[k]=-change
        elif kind==1:
            del active[k]
        else:
            active[k]-=change
        assert len(active)==len({m for m,s in active})
        peak=max(peak,sum(legs[key]['debit'] for key in active))
        peakfund=max(peakfund,sum(active.values()))
    assert not active and cash==sum(legs[key]['net'] for key in keys)
    return dict(count=len(keys),starts=len({s for m,s in keys}),days=sorted({vienna(s)[:10] for m,s in keys}),
                peak_entry_debit=peak,peak_with_funding=peakfund,minimum_initial_cash=need,net=cash,
                overlap_ms=overlap,overlap_minutes=round(overlap/60000,6))

by={m:{s for h,s in legs if h==m} for m in (120,240)}
common=sorted(by[120]&by[240])
results={'missing':missing,'all':aggregate(legs),'common':aggregate([k for k in legs if k[1] in common]),
         'funding_ms':sorted({t for leg in legs.values() for t in leg['fund']})}
for m in by:
    results[str(m)]=aggregate([(m,s) for s in by[m]])
    results[str(m)+'_common']=aggregate([(m,s) for s in common])
results['paired_starts']=[]
for s in common:
    x,y=legs[120,s]['net'],legs[240,s]['net']
    results['paired_starts'].append(dict(signal=vienna(s),net120=x,net240=y,diff240_120=y-x,combined=x+y))
results['common_diff240_120']=sum(r['diff240_120'] for r in results['paired_starts'])
print(json.dumps(results,default=str,indent=2))
