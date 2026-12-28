from pathlib import Path
from decimal import Decimal as D
from collections import defaultdict
import json,csv,hashlib,sys
from budget import require
root=Path(__file__).resolve().parents[1]
def read(p):return json.loads((root/p).read_bytes(),parse_float=D)
def eq(x,y):require(abs(D(x)-D(y))<D('1e-7'),'account difference')
def report():
    require(hashlib.sha256((root/'raw105/freeze-183/freeze.json').read_bytes()).hexdigest()=='839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde','freeze')
    refs=read('raw135/refs.json')
    table=[]; changes=defaultdict(D);entries=defaultdict(list)
    for name in sorted(refs):
        s=read('raw135/acct/'+name+'.json')
        initial=s['initial']
        mark=s['equity']-initial
        mr=name.startswith('mr-paper')
        t=s['last']*1000 if mr else s['observed_until']
        require(1767225600000<=t<1798758000000,'time')
        if mr:
            require(s['paper'] and s['closed']==[],'MR')
            eq(mark,sum(x['net'] for x in s['positions'].values()))
        else:require(s['live'] is False,'live')
        net=[];fees=funding=hours=0
        paths=['raw80/'+name,'raw130/'+name,'raw135/new/'+name]
        if name=='v12-maker108':paths+=['raw85/events']
        for path in paths:
            for file in sorted((root/path).glob('*.json')):
                for e in read(file):
                    if e['action']!='exit':continue
                    p=e.get('position',e)
                    begin=p['at'];end=e.get('exit_time',e['at'])
                    require(1767225600000<=begin<end<=t,'period')
                    coin=e.get('coin') or s['market'].split('-')[0]
                    q=p['qty'] if 'qty' in p else p['amount']/p['entry']
                    buy=q*p['entry'];sell=q*(e['price'] if 'price' in e else p['mark'])
                    cost=buy*D('.0002' if name=='v12-maker108' else '.0007')+sell*D('.0007')
                    eq(sell-buy-cost-p['funding'],e['net'])
                    net.append(e['net']);fees+=cost;funding+=p['funding']
                    changes[begin]+=buy;changes[end]-=buy
                    hours+=buy*(end-begin)/3600000
                    entries[(coin,begin)].append(name)
        pos=s.get('positions',{})
        if s.get('position'):pos={s['market'].split('-')[0]:s['position']}
        exposure=0
        for coin,x in pos.items():
            value=x['entry']*x['qty']
            begin=x['at']*(1000 if mr else 1)
            require(1767225600000<=begin<=t,'position')
            exposure+=value
            hours+=value*(t-begin)/3600000
            if not mr:
                changes[begin]+=value
                entries[(coin,begin)].append(name)
        require(len(net)==(0 if mr else s['closed']),'count')
        if not mr:eq(sum(net),s.get('realized',s['net']) if 'market' not in s and not name.endswith('5000') else s['net'])
        table.append(dict(name=name,asof=t,capital=initial,closed=len(net),open=len(pos),realized=sum(net),pct=sum(net)*100/initial,
             marked=mark,closed_cost=fees,closed_funding=funding,without_best=sum(net)-max(net) if len(net)>1 else None,
             open_nominal=exposure,notional_hours=hours))
    require(len(table)==25,'scope')
    gross=peak=0
    for t,delta in sorted(changes.items()):
        gross+=delta
        if gross>peak:peak=gross;when=t
    independent=read('independent135/results.json')['v12']
    eq(peak,independent['peak']['notional']);eq(gross,independent['open_nominal'])
    require(len(entries)==independent['unique'],'coverage')
    return sorted(table,key=lambda r:-r['pct']),dict(peak=peak,at=when,v12_open=gross,unique=len(entries),legs=sum(map(len,entries.values())),
          closed=sum(r['closed'] for r in table),opened=sum(r['open'] for r in table),realized=sum(r['realized'] for r in table),marked=sum(r['marked'] for r in table),release=False)
if __name__=='__main__':
    rows,summary=report()
    if '--csv' in sys.argv:
        w=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
    else:print(json.dumps(summary,default=str,indent=2))
