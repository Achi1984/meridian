"""ECO81–85. Read-only reconciliation. No broker, network or trading logic."""
import json,sys,hashlib,csv
from decimal import Decimal as D
from pathlib import Path
from statistics import median
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'end80'))
from audit80 import audit,check,near
def get(path):
    return json.loads((root/'raw85'/path).read_bytes(),parse_float=D)
def stamp(t):
    check(type(t)==int and 0<t<1798758000000,'outside observation scope')
    return t
def state(a):
    file=a['branch']+'.json'
    data=(root/'raw85'/file).read_bytes()
    check(hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==a['source_blob_sha'],'git state')
    return get(file)
def settle(old,a,events):
    b=state(a)
    check(not b['live'] and not b['positions'] and not b['pending'] and near(b['equity'],a['equity_usdt']),'maker')
    prev=json.loads((root/'raw80/v12-maker108.json').read_bytes(),parse_float=D)
    owed={k:p['funding'] for k,p in prev['positions'].items()}
    cost=prev['cost']
    tr={}
    for e in sorted(events,key=lambda e:e.get('at',e.get('until'))):
        t=stamp(e.get('at',e.get('until')))
        check(prev['observed_until']<t<=a['observed_ms'],'maker time')
        if e['action'] in ('missed','blocked'):continue
        coin=e['coin']
        check(coin in owed,'unknown or duplicate')
        p=prev['positions'][coin]
        if e['action']=='funding':
            check(near(e['price']*p['qty']*e['rate'],e['paid']),'rate')
            owed[coin]+=e['paid']
            continue
        q=e['position']
        check(e['action']=='exit' and all(q[k]==p[k] for k in ('qty','entry','at','signal','amount')),'position')
        proceeds=p['qty']*q['mark']
        fee=proceeds*D('.0007')+p['amount']*D('.0002')
        flow=owed.pop(coin)
        net=proceeds-p['amount']-fee-flow
        oldmark=p['qty']*p['mark']*D('.9993')-p['amount']*D('1.0002')-p['funding']
        check(near(net,e['net']) and near(fee,e['cost']) and near(q['funding'],flow),'exit')
        cost+=proceeds*D('.0007')
        tr[coin]=dict(net=net,delta=net-oldmark,fee=fee,funding=-flow)
    check(not owed and old['closed']+len(tr)==a['closed'] and near(cost,a['reported_cost_usdt']),'maker costs')
    for k,j in [('realized_net_usdt','net'),('total_net_usdt','delta')]:
        check(near(a[k]-prev['realized' if j=='net' else 'net'],sum(t[j] for t in tr.values())),'bridge')
    check(near(-prev['funding']+sum(t['funding'] for t in tr.values()),-a['reported_funding_usdt']),'maker funding')
    return tr
def wld(d):
    b=d['accounts']['baseline']
    p=b['position']
    check(not d['orders_placed'] and p['side']==-1 and len(b['ledger'])==b['trades'],'scope WLD')
    lags=[]
    for e in b['ledger']+[p]:
        entry=stamp(e.get('entry_ms',e.get('entryAt')))
        seen=stamp(e['signal_observed_ms'])
        check(seen<=stamp(e['entry_receipt_ms'])<=stamp(d['observed_ms']),'receipt')
        lags.append(seen-entry)
        if 'gross' in e:check(near(e['gross']-e['fees']-e['slippage']-e['funding_paid'],e['net']),'WLD cost')
    check(near(sum(e['net'] for e in b['ledger']),b['net']),'WLD net')
    fill=d['last_close']*(1+d['rules']['impact_per_side'])
    fee=(p['entryFill']+fill)*p['quantity']*d['rules']['fee_per_side']
    net=(p['entryFill']-fill)*p['quantity']-fee-p['funding_paid']
    check(near(net,b['unrealized_net']) and near(net+b['net'],b['total_net']),'WLD open')
    return dict(late_closed=sum(v>0 for v in lags[:-1]),median_ms=median(lags[:-1]),latest_ms=lags[-1],
                receipt_ms=p['entry_receipt_ms']-p['entryAt'],realized=b['net'],marked=b['total_net'],open=net)
def demo(p,tr):
    check(p['demo'] and all(t['demo'] and t['fees']==0 for t in tr),'demo')
    net=sum(t['realizedPnl'] for t in tr)
    mark=sum(t['unrealizedPnl'] for t in p['positions'])
    check(near(p['balance']-100000,net) and near(p['equity']-p['balance'],mark),'demo snapshot')
    without=sum(t['realizedPnl'] for t in tr if t['symbol'] not in ('XAU/USD','XAU/USDT'))
    return dict(closed=len(tr),realized=net,marked=net+mark,open=mark,ex_gold=without)
def mr(a,b):
    positions=b['positions']
    check(b['paper'] and not b['closed'] and len(positions)==a['open'],'MR position')
    for p in positions.values():
        check(stamp(p['at']*1000)<=stamp(p['updated']*1000) and near(p['side']*p['qty']*(p['mark']-p['entry'])-p['cost']+p['funding'],p['net']),'MR net')
    for k,z in [('cost','reported_cost_usdt'),('funding','reported_funding_usdt'),('net','total_net_usdt')]:
        check(near(sum(p[k] for p in positions.values()),a[z]),'MR '+k)
def run():
    base=audit()
    prev={x['name']:x for x in base['ranking']}
    d=get('report.json')
    check(not d['capture_failed'] and len(d['accounts'])==len(prev)==25,'scope')
    rows=[]
    for a in d['accounts']:
        name=a['branch']
        old=prev.pop(name)
        check(a['health']=='fresh' and stamp(a['observed_ms'])<=stamp(d['as_of_ms']) and old['capital']==a['initial_usdt'],'time or capital')
        check(near(a['equity_usdt']-old['capital'],a['total_net_usdt']),'equity')
        if a['family']=='maker':
            maker=settle(old,a,[e for f in (root/'raw85/events').glob('*.json') for e in get('events/'+f.name)])
        else:
            check(a['closed']==old['closed'] and near(a['realized_net_usdt'],old['realized']),'needs new ledger')
            if a['family']=='mr':mr(a,get(name+'.json'))
            else:check(not a['open'] and near(a['total_net_usdt'],old['marked']),'change')
        if name=='v12-algo-240':
            b=state(a)
            check(not b['live'] and b['position'] is None and near(b['net'],a['total_net_usdt']),'algo')
        cost=a['reported_cost_usdt']
        funding=a['reported_funding_usdt']
        if a['family']=='single':
            check(cost is None and funding is None,'single')
            cost,funding=old['closed_fees'], -old['paid']
        elif a['family']!='mr': funding=-funding
        rows.append(dict(name=name,role=a['role'],closed=a['closed'],opened=a['open'],realized=a['realized_net_usdt'],
                    marked=a['total_net_usdt'],change=a['total_net_usdt']-old['marked'],cost=cost,funding=funding))
    totals={k:sum(r[k] for r in rows) for k in list(rows[0])[2:]}
    return dict(totals=totals,exits=maker,wld=wld(get('wld.json')),demo=demo(get('demo2.json'),get('trades.json')),
                accounts=rows,release=False)
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
