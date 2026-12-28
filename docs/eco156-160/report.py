"""ECO156–160. Read-only receipts, stress and lock verification."""
from pathlib import Path
import sys,json,hashlib
from decimal import Decimal as D
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/n) for n in ('end150','eco146-150','end140','eco136-140')]
from audit import details,equal,read,verify,need,local
from recheck import derive

def receipt():
    old=read('raw155/algo.json')
    s=read('raw160/latest.json')
    delta=read('raw160/delta.json')
    v=verify(old,s,delta)
    p=old['position']
    bars=read('raw160/bars.json')['data'][::-1]
    need(len(bars)==17 and all(int(x[0])==p['at']+900000*i and x[-1]=='1' for i,x in enumerate(bars)),'bars')
    equal(bars[0][1],p['entry'])
    t=int(bars[-1][0])
    rates=read('raw160/funding.json')['data']
    need(int(rates[0]['fundingTime'])==1798444800000 and all(r['instId']==s['market'] and int(r['fundingTime'])<p['at'] for r in rates),'funding')
    px=D(bars[-1][1])
    gross=(px-p['entry'])*p['qty']
    fees=(px+p['entry'])*p['qty']*D('.0007')
    if v['net'] is not None:
        equal(v['net'],gross-fees)
        x,=[x for x in delta if x.get('action')=='exit']
        equal(x['price'],px)
        equal(x['funding'],0)
    return dict(asof=local(s['observed_until']),exit_model=local(t),px=px,gross=gross,fees=fees,
                calculated=gross-fees,receipt=v,closed=s['closed'],realized=s['net'],execution_verified=False)

def duplicates():
    rs=details()
    x,=read('raw155/52287564082-1.json')
    rs.append(dict(account='v12-algo-120',entry=x['at'],end=x['exit_time'],coin='ALGO',source='raw155/52287564082-1.json',net=x['net']))
    g=defaultdict(list)
    strict=defaultdict(list)
    for r in rs:
        z,=[i for i in read(r['source']) if i['action']=='exit' and i.get('position',i)['at']==r['entry'] and i.get('coin',r['coin'])==r['coin']]
        p=z.get('position',z)
        key=(r['coin'],r['entry'],r['end'],p['entry'],z.get('price',p.get('mark')))
        g[key].append(r['account'])
        size=p['amount'] if 'amount' in p else p['qty']*p['entry']
        strict[key+(size.quantize(D('0.00000001')),r['net'].quantize(D('0.00000001')))].append(r['account'])
    ref=read('verify160/result.json')
    equal(sum(r['net'] for r in rs),ref['net'])
    need(len(g)==ref['roundtrip']['unique'] and len({k[:2] for k in g})==ref['entry']['unique'],'groups')
    pos,_=derive()
    pos['v12-algo-120','ALGO',x['at']]=(x['exit_time'],D(1000))
    def held(t):return {k:n for k,(end,n) in pos.items() if k[2]<=t and (end is None or t<end)}
    peak=max((sum(held(t).values()),t) for _,_,t in pos)
    equal(peak[0],ref['peak']['nominal'])
    by=defaultdict(list)
    for (_,coin,t),n in held(peak[1]).items():by[coin,t].append(n)
    excess=peak[0]-sum(max(v) for v in by.values())
    equal(excess,ref['peak']['entry']['excess_above_largest'])
    return dict(same_nominal_and_net=[dict(coin=k[0],entry=local(k[1]),amount=k[5],net=k[6],accounts=v)
                for k,v in strict.items() if len(v)>1],strict_unique=len(strict),peak=peak[0],time=local(peak[1]),excess=excess,entry_groups=len(by),
                matches=[dict(coin=k[0],start=local(k[1]),end=local(k[2]),entry=k[3],exit=k[4],accounts=v)
                         for k,v in g.items() if len(v)>1])

def exposure():
    out={}
    for path in sorted(root.glob('raw160/accounts/*.json')):
        s=read(path)
        mr=path.name.startswith('mr-')
        t=s['last']*1000 if mr else s['observed_until']
        need((s['paper'] if mr else not s['live']) and t<1798758000000,'scope')
        ps=s.get('positions',{}) if not s.get('position') else {s['market'].split('-')[0]:s['position']}
        out[path.stem]=dict(time=local(t),positions={c:D(p.get('side',1))*p['entry']*p['qty'] for c,p in ps.items()})
    need(len(out)==25,'coverage')
    w=read('raw160/wld.json')
    need(w['mode']=='forward_paper' and not w['orders_placed'] and w['next_ms']<1798758000000,'WLD')
    p=w['accounts']['baseline']['position']
    out['WLD']=dict(time=local(w['next_ms']),positions={'WLD':p['side']*p['quantity']*p['entryFill']} if p else {})
    nums=[n for row in out.values() for n in row['positions'].values()]
    return dict(accounts=out,long=sum(n for n in nums if n>0),short=sum(-n for n in nums if n<0),gross=sum(map(abs,nums)))

def run():
    f=read('raw105/freeze-183/freeze.json')
    need(f['state']=='LOCKED' and f['owner_approval'] is None and not any(f[k] for k in ('orders','ingest','parameter_selection','interim_performance')),'lock')
    d=duplicates()
    x=exposure()
    current=receipt()
    cohort=[read(f) for f in root.glob('raw160/accounts/v12-*.json')]
    net=sum(s.get('realized',s['net']) for s in cohort)
    total=sum(s['closed'] for s in cohort)
    need(total==76 and current['receipt']['state']=='paper_reconciled','journal scope')
    equal(net,D(read('verify160/result.json')['net'])+current['receipt']['net'])
    return dict(current_closed=total,current_net=net,algo=current,history=d,asynchronous=x,stress=[dict(pct=i,peak_pnl=-d['peak']*i/100,
        down=(x['short']-x['long'])*i/100,up=(x['long']-x['short'])*i/100,adverse=-x['gross']*i/100) for i in (1,5,10,20)],release=False)
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
