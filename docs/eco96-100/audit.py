"""Frozen offline comparison, observations only."""
from simulator import *
import json
from check import read,algo,tape,stops,gold
def replay():
    bars={}
    for path in sorted((ROOT/'tape40').glob('bars*.json')):
        for x in read(path)['data']:
            b=Bar(int(x[0]),*map(D,x[1:6]),x[-1]=='1')
            need(bars.setdefault(b.start,b)==b,'revision')
    g=read('gate60.json')
    out=[]
    for a,r in zip(algo(),g['rows'],strict=True):
        t=a['old_price_time']
        # Synthetic batch receipt at known availability bound, never inferred real latency.
        batch=[Packet(bars[u],r['reference'],i+1) for i,u in enumerate(range(t-97*BAR,t,BAR))]
        e=stream(batch)
        need(e.key==a['key'] and e.matched and e.available_by==t+a['available_lag_ms'],'inconsistent')
        need(e.available_by>t and r['actual'] is None and a['receipt'] is None,'unverified')
        out.append(dict(n=r['n'],batch_lag_ms=e.available_by-t,old_price_valid=False,
                        evidence='missing',normal=D(r['debit'])<=D(r['cap']),
                        stress=D(r['stress_debit'])<=D(r['cap'])))
    return out

def wld():
    d=read('raw100/wld-breakout-forward.json')
    p=d['accounts']['baseline']['position']
    need(not d['orders_placed'] and p==read('raw95/wld-breakout-forward.json')['accounts']['baseline']['position'],'position')
    t=p['entry_receipt_ms']
    prev=tape()
    a=list(reversed(read('raw100/tape.json')['data']))
    known={x['tradeId']:x for name in ['raw90/tape.json','raw95/more.json'] for x in read(name)['data']}
    need(len(a)==100 and int(a[0]['ts'])<t<int(a[-1]['ts']),'range')
    prices=[]
    for i,x in enumerate(a):
        need(x==known[x['tradeId']] and int(x['tradeId'])==int(a[0]['tradeId'])+i,'sequence')
        if int(x['ts'])>t and x['side']=='sell':
            count=min(int(x['sz']),int(p['quantity'])-len(prices))
            prices.extend([D(x['px'])]*count)
            if len(prices)==int(p['quantity']):break
    need(len(prices)==prev['quantity'] and sum(prices)/len(prices)==prev['print_mean'],'mean')
    return dict(mean=prev['print_mean'],difference=prev['difference_vs_model'],stops=stops(),book_at_receipt=None,execution=None)

def accounts():
    d=read('raw100/report.json')
    tick(d['as_of_ms'])
    a=d['accounts']
    need(not d['capture_failed'] and len(a)==len({x['branch'] for x in a})==25,'scope')
    realized=marked=latest=D(0)
    for x in a:
        tick(x['observed_ms'])
        need(x['observed_ms']<=d['as_of_ms'] and abs(x['equity_usdt']-x['initial_usdt']-x['total_net_usdt'])<D('.00001'),'balance')
        realized+=x['realized_net_usdt']
        marked+=x['total_net_usdt']
        if x['family']!='mr':
            need(not x['open'],'new exposure')
            continue
        b=read('raw100/'+x['branch']+'.json')
        need(b['paper'] and not b['closed'] and b['last']*1000>=x['observed_ms'],'status')
        tick(b['last']*1000)
        val=sum(p['side']*p['qty']*(p['mark']-p['entry'])-p['cost']+p['funding'] for p in b['positions'].values())
        need(abs(val-b['equity']+b['initial'])<D('0.00001'),'MR')
        latest+=val
    return dict(as_of=d['as_of_ms'],closed=sum(x['closed'] for x in a),realized=realized,marked=marked,
                mr_snapshot=marked-realized,mr_direct=latest,indicative=realized+latest)
if __name__=='__main__':
    print(json.dumps(dict(accounts=accounts(),algo=replay(),wld=wld(),gold=gold(),release=False),default=str,indent=2))
