from guard import *
from pathlib import Path
import sys,json,zipfile
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'end55'))
import receive52
def read(p):return json.loads((root/p).read_bytes(),parse_float=D)

def algo():
    bars={}
    for path in sorted((root/'tape40').glob('bars*.json')):
        for x in read(path)['data']:
            b=Bar(int(x[0]),*map(D,x[1:6]),x[-1]=='1')
            need(bars.setdefault(b.start,b)==b,'revision')
    evidence=[]
    for r in receive52.run()['rows']:
        t=r['at']
        e=receive([bars[k] for k in range(t-97*BAR,t,BAR)],r['inputs_by'])
        need(e.matched and e.end==t and r['fill'] is None,'reference')
        evidence.append(dict(key=e.key,available_lag_ms=e.available_by-t,old_price_time=t,
                             receipt=r['receipt'],decision=r['decision'],fill=r['fill'],verified=False))
    return evidence

def stops():
    trades=read('raw95/wld-breakout-forward.json')['accounts']['baseline']['ledger']
    results=[]
    for n,day in [(6,17),(16,22)]:
        r=trades[n-1]
        name='WLD-USDT-SWAP-trades-2026-12-'+str(day)
        with zipfile.ZipFile(root/'raw95'/(name+'.zip')) as z:
            with z.open(name+'.csv') as stream:
                next(stream)
                hits=[]
                for line in stream:
                    symbol,tid,side,price,qty,ts=line.strip().split(b',')[:6]
                    t=int(ts)
                    if r['entry_ms']<=t<r['exit_bar_ms']+1800000:
                        need(symbol==b'WLD-USDT-SWAP','instrument')
                        if (D(price.decode())-r['entry_fill'])*r['side']<=-r['entry_fill']/50:hits.append((t,int(tid)))
        hit=min(hits)
        ref=read('events40.json')['wld'][n-1]
        need(hit==(ref['stop'],ref['stop_print'][0]),'stop')
        results.append(dict(n=n,touch=hit[0],before_receipt_ms=r['entry_receipt_ms']-hit[0],
                            after_signal_ms=hit[0]-r['signal_observed_ms'],fill=None))
    return results

def tape():
    d=read('raw95/wld-breakout-forward.json')
    p=d['accounts']['baseline']['position']
    need(not d['orders_placed'] and p['side']==-1,'scope')
    rows={}
    for name in ('raw90/tape.json','raw95/more.json'):
        for x in read(name)['data']:
            need(x['instId']==d['instrument'] and rows.setdefault(int(x['tradeId']),x)==x,'tape')
    ids=sorted(rows)
    need(ids==list(range(ids[0],ids[-1]+1)),'missing trade')
    start=p['entry_receipt_ms']
    last=0
    size=0
    value=D(0)
    target=int(p['quantity'])
    for k in ids:
        x=rows[k]
        t=int(x['ts'])
        tick(t)
        need(t>=last,'sequence')
        last=t
        if t<=start or x['side']!='sell':continue
        amount=min(target-size,int(x['sz']))
        value+=amount*D(x['px'])
        size+=amount
        if size==target:break
    need(size==target and int(rows[ids[0]]['ts'])<start,'coverage')
    return dict(quantity=size,print_mean=value/size,elapsed_ms=t-start,
                difference_vs_model=value-size*p['entryFill'],fill=None)

def gold():
    out=[]
    for symbol in ['XAU/USD','XAU/USDT']:
        tr=[t for t in read('raw95/gold.json') if t['symbol']==symbol]
        need(len(tr)==len({t['closedAt'] for t in tr}) and len({t['openedAt'] for t in tr})==1,'count')
        pnl=volume=nominal=margin=0
        for t in tr:
            need(t['demo'] and t['side']=='short' and t['fees']==0,'scope')
            q=t['quantity']
            x=q*t['entryPrice']
            y=q*t['exitPrice']
            need(x-y==t['realizedPnl'],'gold net')
            nominal+=x
            margin+=x/t['leverage']
            volume+=x+y
            pnl+=x-y
        out.append(dict(symbol=symbol,nominal=nominal,margin_proxy=margin,net=pnl,turnover=volume,
                        break_even_bp=pnl*10000/volume,reported_fees=0,actual_financing=None))
    return out

def shared():
    positions={}
    for f in sorted((root/'raw90').glob('mr-*.json')):
        for symbol,p in read(f)['positions'].items():
            positions.setdefault((symbol,p['at'],p['entry'],p['side'],p['qty']),[]).append(f.stem)
    return [dict(symbol=k[0],accounts=v,entry_value=k[2]*k[4]) for k,v in positions.items()]
if __name__=='__main__':
    print(json.dumps(dict(algo=algo(),stops=stops(),prints=tape(),gold=gold(),groups=shared(),release=False),default=str,indent=2))
