"""One-shot public depth diagnostic. No trading endpoints or credentials."""
import csv, json, time
from pathlib import Path
from decimal import Decimal as D
from urllib.request import urlopen
from urllib.parse import urlencode

HERE=Path(__file__).resolve().parent
BASE={'Binance':'https://fapi.binance.com/fapi/v1/', 'OKX':'https://www.okx.com/api/v5/'}
CUT=1798761600000
TARGET=D('25')

def now():
    t=time.time_ns()//1000000
    if t>=CUT: raise SystemExit('reserved period')
    return t

def read(v,path,**query):
    now()
    url=BASE[v]+path+('?' + urlencode(query) if query else '')
    with urlopen(url, timeout=7) as f:
        data=json.loads(f.read(8000000))
    now()
    if v=='OKX':
        if data['code']!='0': raise ValueError('OKX '+str(data['code']))
        return data['data']
    return data

def positive(x):
    d=D(str(x))
    if not d.is_finite() or d<=0: raise ValueError('bad quantity')
    return d

def rules(v,r):
    if v=='Binance':
        if r['contractType']!='PERPETUAL' or r['quoteAsset']!='USDT' or r['status']!='TRADING':
            raise ValueError('inactive')
        f={x['filterType']:x for x in r['filters']}
        m=f['MARKET_LOT_SIZE']
        return D(1),positive(m['stepSize']),positive(m['minQty']),positive(m['maxQty']),positive(f['MIN_NOTIONAL']['notional'])
    if r['state']!='live' or r['ctType']!='linear' or r['settleCcy']!='USDT' or r['ctValCcy']!=r['instId'].split('-')[0]:
        raise ValueError('inactive or unsupported')
    return positive(r['ctVal'])*positive(r.get('ctMult') or 1),positive(r['lotSz']),positive(r['minSz']),positive(r['maxMktSz']),None

def levels(rows,side):
    data=[(positive(row[0]),positive(row[1])) for row in rows[:20]]
    if not data or any((b-a)*side<=0 for (a,_),(b,_) in zip(data,data[1:])):
        raise ValueError('bad levels')
    return data

def sweep(data,qty):
    left=qty
    value=D(0)
    for i,(px,sz) in enumerate(data,1):
        take=min(left,sz)
        value+=take*px
        left-=take
        if not left: return value/qty,i
    return None

def analyze(v,meta,book,received):
    factor,step,lo,hi,mn=rules(v,meta)
    t=int(book['T' if v=='Binance' else 'ts'])
    if t>=CUT or received>=CUT or not 0<=received-t<=60000: raise ValueError('stale or future')
    bids=levels(book['bids'],-1)
    asks=levels(book['asks'],1)
    bid,ask=bids[0][0],asks[0][0]
    if ask<=bid: raise ValueError('crossed')
    out=dict(book_ms=t,age_ms=received-t,bid=bid,ask=ask,spread_bp=20000*(ask-bid)/(ask+bid),
             factor=factor,step=step,minimum=lo,maximum=hi,min_value=mn)
    for name,data in [('sell',bids),('buy',asks)]:
        best=data[0][0]
        qty=(TARGET//(best*factor*step))*step
        out[name+'_qty']=qty
        out[name+'_depth']=sum(px*sz*factor for px,sz in data)
        status='size'
        if lo<=qty<=hi:
            fill=sweep(data,qty)
            status='insufficient'
            if fill:
                vwap,n=fill
                notional=vwap*qty*factor
                out[name+'_value']=notional
                out[name+'_vwap']=vwap
                out[name+'_levels']=n
                status='below_min' if mn and notional<mn else 'modeled'
        out[name]=status
    return out

def err(e):
    return type(e).__name__+' '+str(e)[:100]

def main():
    now()
    path=HERE.parent/'m13'/'ok100'
    if not path.exists(): path=HERE.parent/'ok100'
    jobs=set()
    for i in [0,80]:
        with (path/f'panel{i}.csv').open() as f:
            jobs.update((a['venue'],a['coin']) for a in csv.DictReader(f))
    if len(jobs)!=158: raise ValueError('scope')
    result=[]
    with (HERE/'books.jsonl').open('w') as raw:
        for v in BASE:
            try:
                if v=='OKX':
                    metas={m['instId']:m for m in read(v,'public/instruments',instType='SWAP')}
                else:
                    metas={m['symbol']:m for m in read(v,'exchangeInfo')['symbols']}
                mts=now()
            except Exception as e:
                for venue,c in sorted(jobs):
                    if v==venue: result.append(dict(venue=v,coin=c,error='metadata '+err(e)))
                continue
            for venue,c in sorted(jobs):
                if v!=venue: continue
                inst=c if v=='Binance' else c[:-4]+'-USDT-SWAP'
                rec=dict(venue=v,coin=c,metadata_ms=mts,error='')
                result.append(rec)
                if inst not in metas:
                    rec['error']='unlisted'
                    continue
                meta=metas[inst]
                try:
                    rules(v,meta)
                    time.sleep(.15)
                    if v=='Binance': book=read(v,'depth',symbol=inst,limit=20)
                    else: book,=read(v,'market/books',instId=inst,sz=20)
                    ts=now()
                    rec['received_ms']=ts
                    print(json.dumps([v,c,ts,meta,book],separators=(',',':')),file=raw)
                    rec.update(analyze(v,meta,book,ts))
                except Exception as e:
                    rec['error']=err(e)
    with (HERE/'books.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in result for k in r)))
        writer.writeheader()
        writer.writerows(result)

if __name__=='__main__': main()
