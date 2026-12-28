"""Static operational reconciliation. Run from the private package."""
from pathlib import Path
import sys,json,hashlib
from decimal import Decimal as D
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'end140'))
from receipt import read,verify,need
from recheck import derive,local
from collections import defaultdict

def reconcile():
    s=read('raw145/algo.json')
    receipt=verify(read('raw140/algo.json'),s,read('raw145/delta.json'))
    need(hashlib.sha256((root/'raw105/freeze-183/freeze.json').read_bytes()).hexdigest()=='839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde','freeze')
    spec=read('l235/ALGO-spec.json')['data'][0]
    need(spec['instId']==s['market'] and spec['lotSz']==spec['minSz']=='1' and spec['ctVal']=='10','lots')
    p=read('raw140/algo.json')['position']
    model=p['qty']/10
    tape=read('raw125/tape1798450366180.json')['data'][::-1]
    from datetime import datetime
    stamp,kind,body=(root/'raw120/entry.log').read_text().split(' ',2)
    need(kind=='ALGO_240_PAPER' and json.loads(body,parse_float=D)['position']==p,'log identity')
    ref=int(datetime.fromisoformat(stamp).timestamp()*1000)
    need(len(tape)==100 and int(tape[0]['ts'])<ref<int(tape[-1]['ts'])<1798758000000,'coverage')
    for i,r in enumerate(tape):
        need(r['instId']==s['market'] and int(r['tradeId'])==int(tape[0]['tradeId'])+i and (not i or int(r['ts'])>=int(tape[i-1]['ts'])),'sequence')
    buys=[r for r in tape if int(r['ts'])>=ref and r['side']=='buy']
    first=buys[0]
    px=D(first['px'])
    capacity=lambda x:int(s['initial']//(x*10*D('1.0007')))
    loans,closed=derive()
    days=defaultdict(list)
    for (acc,coin,t),(end,n) in loans.items():
        if end:days[local(end)[:10]].append(closed[coin,t][acc])
    other=read('verify145/result.json')
    need(days.keys()==other['days'].keys() and sum(map(len,days.values()))==74,'days')
    for day,nums in days.items():
        row=other['days'][day]
        need(len(nums)==row['exits'] and sum(nums)==D(row['net']) and sum(min(0,x) for x in nums)==D(row['loss_only']),'loss')
    peaks={}
    for coin in {c for a,c,t in loans}:
        rows=[(t,e,n) for (a,c,t),(e,n) in loans.items() if c==coin]
        peaks[coin]=max(sum(n for t,e,n in rows if t<=at and (e is None or e>at)) for at,_,_ in rows)
    need(peaks=={c:D(x['nominal']) for c,x in other['peaks'].items()},'concentration')
    totals={k:sum(D(day[k]) for day in other['days'].values()) for k in ('net','loss_only','fees','funding')}
    return dict(asof=local(s['observed_until']),realized=s['net'],marked=s['equity']-s['initial'],
        receipt=receipt,model_lots=model,model_cap=capacity(p['entry']),log_reference=local(ref),
        first_print=px,print_cap=capacity(px),same_ms_buy_lots=sum(int(r['sz']) for r in buys if r['ts']==first['ts']),
        execution_verified=False,totals=totals,peak_coin=max(peaks,key=peaks.get),release=False)
if __name__=='__main__':print(json.dumps(reconcile(),indent=2,default=str))
