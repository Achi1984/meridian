"""ECO126–130. Static December 2026 records. No broker, no timers."""
import hashlib,json
from decimal import Decimal as D
from pathlib import Path
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
fee=D('.0007')
def read(p):return json.loads((root/p).read_bytes(),parse_float=D)
def need(x,message):
    if not x:raise ValueError(message)
def equal(x,y):need(abs(D(x)-D(y))<D('1e-8'),'account mismatch')
def ceiling(price,budget,bps=7):
    spec=read('l235/ALGO-spec.json')['data'][0]
    need(spec['instId']=='ALGO-USDT-SWAP' and spec['lotSz']==spec['minSz']=='1' and spec['ctVal']=='10','spec')
    need(all(type(v) in (D,int) and D(v).is_finite() and v>0 for v in (price,budget)) and type(bps)==int and bps>=0,'input')
    need(price%D(spec['tickSz'])==0,'price tick')
    cost=price*10*(1+D(bps)/10000)
    lots=int(budget//cost)
    need(lots*cost<=budget<(lots+1)*cost,'boundary')
    return dict(lots=lots,debit=lots*cost,headroom=budget-lots*cost,next_debit=(lots+1)*cost)
def events(name):
    for folder in ('raw80','raw130'):
        for p in sorted((root/folder/name).glob('*.json')):
            for x in read(p):
                if x['action'] in ('entry','exit'):yield x
def check_books():
    reference=[x for x in read('ledger125.json') if x['symbol']=='ALGO']
    review=read('verify130/books.json')
    need(len(reference)==len(review)==4,'coverage')
    for x,y in zip(reference,review):
        for k in ('n','entry_ms','exit_ms','entry','exit','fees','funding'):
            need(D(x[k])==D(y[k]),'book '+k)
        need(D(x['diagnostic'])==D(y['net']) and (x['net'] is not None)==y['within'],'diagnostic')
    return sum(D(r['net']) for r in review if r['within'])
def audit():
    need(hashlib.sha256((root/'raw105/freeze-183/freeze.json').read_bytes()).hexdigest()=='839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde','freeze')
    review=read('verify130/accounts.json')
    bytime=defaultdict(list)
    table={}
    active=D(0)
    current=1798449300000
    for minutes in (60,120,240,480):
        name='v12-algo-'+('paper' if minutes==60 else str(minutes))
        s=read('raw130/'+name+'.json')
        need(s['live'] is False and s['market']=='ALGO-USDT-SWAP' and s['observed_until']==1798453800000 and s.get('minutes',60)==minutes,'snapshot')
        exits={}
        gross=fees=funding=0
        for x in events(name):
            if x['action']!='exit':continue
            t=x['at']
            need(t not in exits and s['start']<=t<x['exit_time']<=s['observed_until'],'duplicate or clock')
            equal((x['price']-x['entry'])*x['qty'],x['gross'])
            cost=x['entry_fee']+x['exit_fee']
            equal(cost,fee*x['qty']*(x['entry']+x['price']))
            n=x['gross']-cost-x['funding']
            equal(n,x['net'])
            equal(n,review[name]['closed_by_timestamp'][str(t)])
            exits[t]=n
            bytime[t].append(minutes)
            gross+=x['gross'];fees+=cost;funding+=x['funding']
        need(len(exits)==s['closed']==review[name]['n'],'trade count')
        net=gross-fees-funding
        equal(net,s['net'])
        pos=s['position']
        opened=0
        if pos:
            need(pos['at']==current and pos['at'] not in exits,'position')
            active+=pos['entry']*pos['qty']
            opened=pos['qty']*(s['mark']*(1-fee)-pos['entry'])-pos['entry_fee']-pos['funding']
        row=dict(n=len(exits),gross=gross,fees=fees,funding=funding,net=net,marked=net+opened,double_fees=net-fees,ex_best=net-max(exits.values()))
        for k,v in row.items():equal(v,review[name][k])
        equal(row['marked'],s['equity']-s['initial'])
        row.update(current_closed=exits.get(current),current_open=bool(pos),ex_top3=net-sum(sorted(exits.values())[-3:]) if len(exits)>3 else None)
        table[minutes]=row
    entry=read('raw130/v12-algo-240.json')['position']
    return dict(accounts=table,closed_times=dict(sorted(bytime.items())),open_nominal=active,
                due_model_ms=entry['at']+240*60000,actual_exit=None,
                per_account=ceiling(entry['entry'],1000),stress_entry=ceiling(entry['entry'],1000,14),
                partial_l2=check_books(),release=False)
if __name__=='__main__':print(json.dumps(audit(),default=str,indent=2))
