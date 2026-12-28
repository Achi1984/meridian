"""ECO161-162. Fixed ECO120/125 L2 replay and actual GitHub output timestamps."""
from pathlib import Path
from datetime import datetime
import json,csv,sys,statistics
from decimal import Decimal as D
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/x) for x in ('end120','end125')]
from replay import replay
from book import replay as sell
def read(p):return json.loads((root/p).read_bytes(),parse_float=D)
def check(test,msg):
    if not test:raise ValueError(msg)
def eq(x,y):check(abs(D(x)-D(y))<D('1e-8'),'account')
def ms(s):
    t=datetime.fromisoformat(s)
    return int(t.timestamp())*1000+t.microsecond//1000
def run():
    logs=read('raw165/logs.json')
    trades=sorted([x for f in (root/'raw80/v12-algo-240').glob('*.json') for x in read(f) if x['action']=='exit']+read('raw160/delta.json'),key=lambda x:x['at'])
    check(len(logs)==10 and len(trades)==5,'coverage')
    rates={int(x['fundingTime']):D(x['realizedRate']) for x in read('fund40/ALGO-rates.json') if x['instId']=='ALGO-USDT-SWAP'}
    marks={x['t']:D(x['row'][1]) for x in read('fund40/marks.json') if x['symbol']=='ALGO' and x['kind']=='mark' and x['row'][-1]=='1'}
    records=[]
    total=D(0)
    for i,x in enumerate(trades):
        check(x['exit_time']==x['at']+14400000 and x['exit_time']<1798758000000,'period')
        r=dict(n=i+1,paper=x['net'])
        eq(x['qty']*(x['price']-x['entry'])-x['entry_fee']-x['exit_fee']-x['funding'],x['net'])
        for j,k in enumerate(('entry','exit')):
            z=logs[2*i+j]
            t,tag,body=z['line'].split(' ',2)
            s=json.loads(body,parse_float=D)
            at=x['exit_time'] if j else x['at']
            check(tag=='ALGO_240_PAPER' and not s['live'] and s['closed']==i+j and s['observed_until']==at+900000,'journal')
            if j:check(s['position'] is None,'position')
            else:
                check(s['position']['at']==at,'entry')
                eq(s['position']['entry'],x['entry'])
            eq(s['net'],total+j*x['net'])
            a,b=ms(z['cmd']),ms(t)
            check(at+990000<=a<=b<1798758000000,'timeline')
            r.update({k+'_job':z['job'],k+'_model':at,k+'_log':b,k+'_lag_ms':b-at,
                      k+'_post_buffer_ms':a-at-990000,k+'_process_ms':b-a})
        total+=x['net']
        if i<4:
            n=read('depth105.json')['rows'][i]['lots']
            a=replay(('ALGO',r['entry_log'],1,n))
            b=sell(('ALGO',r['exit_log'],-1,n))
            f=sum((rates[t]*marks[t]*10*n for t in range((a['book']//28800000+1)*28800000,b['book']+1,28800000)),D(0))
            cost=a['fee']+b['fee']
            net=b['nominal']-a['nominal']-cost-f
            ok=a['with_fee']<=1000
            r.update(lots=n,buy=a['nominal'],entry_debit=a['with_fee'],sell=b['nominal'],fees=cost,funding=f,
                     l2=net if ok else None,status='paired' if ok else 'budget')
        else:
            check('NoSuchKey' in (root/'raw165/missing.xml').read_text(),'missing')
            r.update(lots=None,buy=None,entry_debit=None,sell=None,fees=None,funding=None,l2=None,status='no_archive')
        records.append(r)
    paired=[x for x in records if x['l2'] is not None]
    lags=[x[k+'_lag_ms'] for x in records for k in ('entry','exit')]
    runtime=[x[k+'_process_ms'] for x in records for k in ('entry','exit')]
    return dict(records=records,median_ms=statistics.median(lags),runtime_ms=statistics.median(runtime),
                paper=total,paired_paper=sum(x['paper'] for x in paired),paired_l2=sum(x['l2'] for x in paired),
                paired_fees=sum(x['fees'] for x in paired),paired_funding=sum(x['funding'] for x in paired),
                full_net=None,release=False)
if __name__=='__main__':
    data=run()
    if '--csv' in sys.argv:
        w=csv.DictWriter(sys.stdout,fieldnames=data['records'][0].keys())
        w.writeheader()
        w.writerows(data['records'])
    else:print(json.dumps(data,default=str,indent=2))
