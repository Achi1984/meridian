"""ECO157–160. Independent V12 receipt reconstruction for static ECO155 snapshots."""
import json
from pathlib import Path
from decimal import Decimal as D
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
def read(p):
    return json.loads(p.read_bytes(),parse_float=D)
def check(test,key):
    if not test:raise ValueError(key)
def same(a,b):
    check(abs(a-b)<D('1e-8'),(a,b))
def groups(rows,n):
    classes=defaultdict(list)
    for row in rows:
        classes[row[:n]].append(row)
    repeated=[g for g in classes.values() if len(g)>1]
    return dict(unique=len(classes),repeated_groups=len(repeated),repeated_rows=sum(map(len,repeated)),
                excess_count=len(rows)-len(classes),repeated_nominal=sum(r[5] for g in repeated for r in g),
                excess_above_largest=sum(sum(r[5] for r in g)-max(r[5] for r in g) for g in repeated),
                repeated_net=sum(r[6] for g in repeated for r in g if r[6] is not None))
def run():
    rows=[]
    seen=set()
    files=sorted(root.glob('raw155/accounts/v12-*.json'))
    for f in files:
        account=f.stem
        s=read(f)
        end=s['observed_until']
        check(s['live'] is False and 1767222000000<=s['start']<=end<1798758000000,account)
        symbol=s.get('market','').split('-')[0]
        def record(c,p,u=None,y=None,net=None):
            key=(c,p['at'],account)
            check(c and key not in seen and s['start']<=p['at']<=end,key)
            seen.add(key)
            if u is not None:check(p['at']<u<=end,key)
            amt=p['amount'] if 'amount' in p else p['qty']*p['entry']
            if 'qty' in p:same(amt,p['qty']*p['entry'])
            check(amt>0,key)
            rows.append((c,p['at'],u,p['entry'],y,amt.quantize(D('0.00000001')),net,account))
        journals=[p for d in ['raw80','raw130','raw135/new'] for p in (root/d/account).glob('*.json')]
        if account=='v12-maker108':journals.extend((root/'raw85/events').glob('*.json'))
        if account=='v12-algo-120':journals.append(root/'raw155/52287564082-1.json')
        realized=[]
        for file in sorted(journals):
            for r in read(file):
                if r['action']!='exit':continue
                p=r.get('position',r)
                price=r['price'] if 'price' in r else p['mark']
                qty=p['qty'] if 'qty' in p else p['amount']/p['entry']
                fee=r['cost'] if 'cost' in r else p['entry_fee']+r['exit_fee']
                net=(price-p['entry'])*qty-p['funding']-fee
                same(net,r['net'])
                realized.append(net)
                record(r.get('coin',symbol),p,r.get('exit_time',r['at']),price,net)
        check(len(realized)==s['closed'],account)
        same(sum(realized),s.get('realized',s['net']))
        if s.get('position'):record(symbol,s['position'])
        for c,p in s.get('positions',{}).items():record(c,p)
    closed=[r for r in rows if r[2] is not None]
    check(len(files)==21 and len(closed)==75,'coverage')
    def snap(t):
        own=[r for r in rows if r[1]<=t and (r[2] is None or t<r[2])]
        gross=sum(r[5] for r in own)
        return dict(ms=t,count=len(own),nominal=gross,shock5=-gross/20,entry=groups(own,2))
    snapshots=[snap(t) for t in sorted(set(r[1] for r in rows))]
    return dict(accounts=len(files),closed=len(closed),net=sum(r[6] for r in closed),entry=groups(closed,2),
                roundtrip=groups(closed,5),all_entry=groups(rows,2),peak=max(snapshots,key=lambda x:x['nominal']),
                peak_excess=max(snapshots,key=lambda x:x['entry']['excess_above_largest']))
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
