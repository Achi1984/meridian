"""ECO121/124/125. December operations only. No orders, new rules or strategy tuning."""
from ledger import exact,root,read,D,need,json,csv
from datetime import datetime
import hashlib,sys
sys.path.insert(0,str(root/'end55'))
from receive52 import verify
def log(name,state):
    t,_,body=(root/'raw120'/name).read_text().split(' ',2)
    need(json.loads(body)==state,'log')
    dt=datetime.fromisoformat(t)
    return int(dt.timestamp())*1000+dt.microsecond//1000
def tape(t):
    rows=read(f'raw125/tape{t}.json')['data'][::-1]
    need(len(rows)==100 and int(rows[0]['ts'])<t<int(rows[-1]['ts']),'bracket')
    for i,x in enumerate(rows):
        need(x['instId']=='ALGO-USDT-SWAP' and int(x['ts'])<1798758000000 and int(x['tradeId'])==int(rows[0]['tradeId'])+i,'sequence')
        if i:need(int(x['ts'])>=int(rows[i-1]['ts']),'clock')
    buys=[x for x in rows if int(x['ts'])>=t and x['side']=='buy']
    first=int(buys[0]['ts'])
    return dict(reference=t,first_buy=first,px=buys[0]['px'],same_ms_lots=sum(int(x['sz']) for x in buys if int(x['ts'])==first))
def algo():
    prev=read('raw120/previous.json')
    entry=read('raw120/algo.json')
    current=read('raw125/algo.json')
    t=prev['next']
    need(t==entry['position']['at'] and entry['position']==current['position'] and not current['live'],'identity')
    candles=read('raw125/bars.json')['data']
    need(len(candles)==97 and all(x[-1]=='1' and int(x[0])==t-(i+1)*900000 for i,x in enumerate(candles)),'bars')
    bars={int(x[0]):dict(time=int(x[0]),**dict(zip('open high low close volume'.split(),map(float,x[1:6])))) for x in candles}
    rates={int(x['fundingTime']):float(x['realizedRate']) for x in read('raw125/rates.json')['data'] if x['instId']=='ALGO-USDT-SWAP'}
    verify(prev,bars,rates)
    times=[t,log('prior.log',prev),log('entry.log',entry)]
    need(times[0]<times[1]<times[2],'order')
    trades=[tape(i) for i in times]
    spec=read('l235/ALGO-spec.json')['data'][0]
    need(spec['ctVal']=='10' and spec['lotSz']=='1','lots')
    p=D(trades[0]['px'])
    need(p==D(str(entry['position']['entry'])),'print')
    lots=int(1000/(p*10*D('1.0007')))
    return dict(inputs_by_ms=times[1]-t,entry_logged_ms=times[2]-t,signal_reproduced=True,receipt=None,prints=trades,
                model_lots=entry['position']['qty']/10,whole_lots_at_model_price=lots,fill=None)
def economics():
    matrix=[]
    for s in ['ALGO','WLD']:
        rows=[x for x in read('ledger125.json') if x['symbol']==s]
        good=[x for x in rows if not x['flags']]
        total=lambda k:sum(D(x[k]) for x in good)
        need(all((x['net'] is None)==bool(x['flags']) for x in rows),'flag')
        need(total('gross')-total('fees')-total('funding')==total('net'),'net')
        matrix.append(dict(market=s,cases=len(rows),calculated=sum('diagnostic' in r for r in rows),screened=len(good),
                        case_ids=[x['n'] for x in good],fees=total('fees'),funding=total('funding'),notional_hours=total('nominal_hours'),
                        hours=sum(D(x['exit_ms']-x['entry_ms'])/3600000 for x in good),partial_net=total('net'),full_net=None))
    demo=exact('raw120/demo.json')
    need(demo['demo'] and demo['balance']==100000+sum(x['realizedPnl'] for x in demo['trades']),'demo')
    for s in ['XAU/USD','XAU/USDT']:
        tr=[x for x in demo['trades'] if x['symbol']==s]
        need(len(set((x['openedAt'],x['entryPrice']) for x in tr))==1,'gold')
        hours=sum(x['entryPrice']*x['quantity']*D(str((datetime.fromisoformat(x['closedAt'])-datetime.fromisoformat(x['openedAt'])).total_seconds()))/3600 for x in tr)
        gross=sum(x['realizedPnl'] for x in tr)
        stress=sum((x['entryPrice']+x['exitPrice'])*x['quantity']*D('.0014') for x in tr)
        matrix.append(dict(market=s,cases=1,legs=len(tr),notional_hours=hours,margin_hours_proxy=hours/tr[0]['leverage'],funding=None,after14_before_funding=gross-stress,full_net=None))
    return matrix
def report():
    need(hashlib.sha256((root/'raw105/freeze-183/freeze.json').read_bytes()).hexdigest()=='839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde','freeze')
    return dict(algo=algo(),matrix=economics(),release=False)
if __name__=='__main__':print(json.dumps(report(),default=str,indent=2))
