"""ECO184-185, offline paper diagnostics. No exchange operations."""
import csv,json,sys
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime
from zoneinfo import ZoneInfo
root=Path(__file__).resolve().parents[1]
def load(path):return json.loads((root/path).read_bytes(),parse_float=D)
def check(b):
    if not b: raise ValueError('inconsistent ledger, cost or clock')
def same(a,b):check(abs(a-b)<D('1e-7'))
def stamp(t):
    check(1796083200000<=t<1798758000000)
    return datetime.fromtimestamp(t/1000,ZoneInfo('Europe/Vienna')).isoformat()
def amount(p):
    z=p['qty']*p['entry'] if 'qty' in p else p['amount']
    same(z,p.get('amount',z))
    return z.quantize(D('1e-8'))
def journal(f):
    a=f.stem
    s=load(f)
    sym=s.get('market','').split('-')[0]
    end=s['observed_until']
    check(not s['live'])
    files=[p for k in ('raw80','raw130','raw135/new') for p in (root/k/a).glob('*.json')]
    if a=='v12-maker108':files+=list((root/'raw85/events').glob('*.json'))
    if a=='v12-algo-120':files.append('raw155/52287564082-1.json')
    if a=='v12-algo-240':files.append('raw160/delta.json')
    seen=set()
    rows=[]
    def add(c,p,u,net,fee):
        t=p['at']
        check(c and (c,t) not in seen and s['start']<=t<=end and (u is None or t<u<=end))
        stamp(t)
        seen.add((c,t))
        z=amount(p)
        ef=z*(D('.0002') if a=='v12-maker108' else D('.0007'))
        same(p.get('entry_fee',ef),ef)
        rows.append(dict(t=t,u=u,z=z,ef=ef,net=net,fees=fee,funding=p['funding'] if u else 0))
    for path in sorted(files,key=str):
        for x in load(path):
            if x['action']!='exit':continue
            p=x.get('position',x)
            z=amount(p)
            proceeds=(x['price'] if 'price' in x else p['mark'])*p.get('qty',z/p['entry'])
            fee=x['cost'] if 'cost' in x else x['entry_fee']+x['exit_fee']
            same(fee,proceeds*D('.0007')+z*(D('.0002') if a=='v12-maker108' else D('.0007')))
            same(proceeds-z-fee-p['funding'],x['net'])
            add(x.get('coin') or sym,p,x.get('exit_time',x['at']),x['net'],fee)
    check(len(rows)==s['closed'])
    net=sum(x['net'] for x in rows)
    same(net,s.get('realized',s['net']))
    for c,p in ({sym:s['position']} if s.get('position') else s.get('positions',{})).items():add(c,p,None,0,0)
    metrics=simulate(rows)
    return rows,dict(account=a,asof=stamp(end),initial=s['initial'],closed=s['closed'],net=net,pct=D(100)*net/s['initial'],
                     marked=s['equity']-s['initial'],extra_vs_initial=max(0,metrics['cash_proxy']-s['initial']),**metrics)
def simulate(rows):
    peak=cash=high=dd=0
    when=None
    for t in sorted({r[k] for r in rows for k in ('t','u') if r[k]}):
        live=[r for r in rows if r['t']<=t and (r['u'] is None or t<r['u'])]
        net=sum(r['net'] for r in rows if r['u'] and r['u']<=t)
        high=max(high,net)
        dd=max(dd,high-net)
        now=sum(r['z'] for r in live)
        if now>peak:peak,when=now,stamp(t)
        cash=max(cash,now+sum(r['ef'] for r in live)-net)
    return dict(peak=peak,peak_at=when,cash_proxy=cash,realized_dd=dd,fees=sum(x['fees'] for x in rows),funding=sum(x['funding'] for x in rows))
def report():
    rows=[];rank=[]
    for f in sorted(root.glob('raw160/accounts/v12-*.json')):
        trades,stats=journal(f)
        rows+=trades
        rank.append(stats)
    rank.sort(key=lambda r:(not r['closed'],-r['pct'],r['account']))
    check(len(rank)==21 and sum(r['closed'] for r in rank)==76)
    if '--csv' in sys.argv:
        w=csv.DictWriter(sys.stdout,fieldnames=rank[0],lineterminator='\n')
        w.writeheader();w.writerows(rank);return
    total={k:sum(r[k] for r in rank) for k in ('initial','closed','net','marked','extra_vs_initial','cash_proxy')}
    total.update(positive=sum(r['net']>0 for r in rank),idle=sum(not r['closed'] for r in rank),combined=simulate(rows))
    w=load('raw160/wld.json')
    b=w['accounts']['baseline']
    check(not w['orders_placed'] and len(b['ledger'])==b['trades'])
    for x in b['ledger']:
        stamp(x['exit_bar_ms'])
        same(x['gross']-x['fees']-x['funding_paid']-x['slippage'],x['net'])
    same(sum(x['net'] for x in b['ledger']),b['net'])
    wld=dict(asof=stamp(w['observed_ms']),closed=b['trades'],net=b['net'],marked=b['total_net'],open_stake=w['rules']['stake_usdt'] if b['position'] else 0)
    mr={}
    for f in sorted(root.glob('raw160/accounts/mr-paper-*.json')):
        s=load(f)
        check(s['paper'])
        mr[f.stem]=dict(asof=stamp(s['last']*1000),marked=s['equity']-s['initial'],open_gross=sum(amount(p) for p in s['positions'].values()))
    check(len(mr)==4)
    print(json.dumps(dict(v12=total,wld=wld,mr=mr,actual_margin=None,safe_reserve=None,release=False),default=str,indent=2))
if __name__=='__main__':report()
