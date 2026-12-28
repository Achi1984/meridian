"""ECO161–162. Independent static slice replay, no orders, no tuning."""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime
import json,gzip,hashlib
base=Path(__file__).resolve().parents[1]
def read(path):return json.loads((base/path).read_bytes(),parse_float=D)
def need(x):
    if not x:raise ValueError('inconsistent archive')
def same(x,y):need(abs(x-y)<D('1e-8'))
def log(path):
    stamp,k,row=(base/path).read_text().split(' ',2)
    d=datetime.fromisoformat(stamp)
    need(k=='ALGO_240_PAPER')
    return int(d.timestamp())*1000+d.microsecond//1000,json.loads(row,parse_float=D)

def fill(leg,output,lots):
    dirname,side=('raw120','asks') if leg=='entry' else ('raw125','bids')
    source,expected,after,digest=read(dirname+'/index.json')[str(output)]
    blob=(base/dirname/(str(output)+'.gz')).read_bytes()
    need(source.startswith('ALGO-USDT-SWAP-') and hashlib.sha256(blob).hexdigest()==digest)
    levels={'asks':{},'bids':{}}
    prev=-1
    end=None
    for i,line in enumerate(gzip.decompress(blob).splitlines()):
        row=json.loads(line)
        t=int(row['ts'])
        need(t>=prev and row['instId']=='ALGO-USDT-SWAP')
        if end and t>end:
            need(t==after)
            break
        if not i:need(t<=output+1000 and row['action']=='snapshot')
        else:need(row['action']=='update')
        if t>output+1000:end=t
        for key,bk in levels.items():
            for px,sz,*_ in row[key]:
                price,size=D(px),D(sz)
                need(price>0 and size>=0)
                if size:bk[price]=size
                else:bk.pop(price,None)
        prev=t
    else:raise ValueError('missing timestamp boundary')
    need(end==expected and max(levels['bids'])<min(levels['asks']))
    out=D(0)
    for px,size in sorted(levels[side].items(),reverse=side=='bids'):
        used=min(size,lots)
        out+=px*10*used
        lots-=used
        if not lots:return out,end
    raise ValueError('insufficient published depth')

def replay():
    raw=sorted([p for p in (base/'raw80/v12-algo-240').glob('*.json')])
    need(len(raw)==4)
    logs={(r['n'],r['leg']):r for r in read('events40.json')['algo']}
    sizes=[row['lots'] for row in read('depth105.json')['rows']]
    rates={int(x['fundingTime']):D(x['realizedRate']) for x in read('fund40/ALGO-rates.json') if x['instId']=='ALGO-USDT-SWAP'}
    marks={x['t']:D(x['row'][1]) for x in read('fund40/marks.json') if x['symbol']=='ALGO' and x['kind']=='mark' and x['row'][-1]=='1'}
    fee=D('.0007')
    trades=[]
    for i,path in enumerate(raw+[base/'raw160/delta.json'],1):
        p,=read(path)
        a,b=p['at'],p['exit_time']
        need(p['action']=='exit' and b-a==14400000 and b<1798758000000)
        if i==5:
            start,x=log('raw120/entry.log')
            end,y=log('raw160/close.log')
            need(x['position']['at']==a and y['closed']==5 and y['position'] is None)
            same(y['net']-x['net'],p['net'])
        else:
            e,f=logs[i,'entry'],logs[i,'exit']
            need((e['at'],f['at'])==(a,b))
            start,end=e['result'],f['result']
        need(a<start<b<end)
        paper=p['qty']*(p['price']-p['entry']-fee*(p['price']+p['entry']))-p['funding']
        same(paper,p['net'])
        row=dict(n=i,entry_lag_ms=start-a,exit_lag_ms=end-b,paper=paper,eligible_net=None)
        if i<5:
            lots=sizes[i-1]
            need(type(lots)==int and lots>0)
            buy,s=fill('entry',start,lots)
            sell,t=fill('exit',end,lots)
            need(s<t)
            funding=sum((rates[k]*marks[k]*lots*10 for k in range((s//28800000+1)*28800000,t+1,28800000)),D(0))
            cost=fee*(sell+buy)
            model=sell-buy-funding-cost
            debit=buy*(1+fee)
            row.update(entry_book=s,exit_book=t,lots=lots,entry=buy,exit=sell,fee=cost,funding=funding,debit=debit,
                       diagnostic=model,reason='budget' if debit>1000 else 'paired',eligible_net=model if debit<=1000 else None)
        else:row.update(reason='no_L2')
        trades.append(row)
    paired=[r for r in trades if r['eligible_net'] is not None]
    paper=sum(x['paper'] for x in paired)
    net=sum(x['eligible_net'] for x in paired)
    return dict(trades=trades,paired_paper=paper,paired_net=net,difference=net-paper,all_paper=sum(x['paper'] for x in trades),
                full_net=None,execution_verified=False)
if __name__=='__main__':print(json.dumps(replay(),default=str,indent=2))
