"""QT186–190. Offline quote snapshots, no order interface."""
from hashlib import sha256
from pathlib import Path
from decimal import Decimal as D
import json
import subprocess
import pandas as pd

ROOT='https://data.binance.vision/data/futures/um/daily/bookTicker/ALGOUSDT/'
CACHE=Path('quotes_data')


def pinned(name,digest):
    raw=Path(name).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(name)
    return raw


def extract():
    s=pd.read_csv('quotes_schedule.csv',parse_dates=['time'])
    pinned('quotes_schedule.csv','090db7e7777441ffb1188a746630172fb01ddf5ba9ee539226dbab1e3b2ac80c')
    wanted=pd.concat([pd.DataFrame(dict(signal=s.time,side=k,at=s.time+pd.Timedelta(minutes=m),minute=s[k]))
                      for k,m in [('buy',1),('sell',121)]]).sort_values('at')
    CACHE.mkdir(exist_ok=True)
    records=[]
    for line in Path('quotes_manifest.txt').read_text().splitlines():
        h,name=line.split()
        day=name[-6:-4]
        path=CACHE/(day+'.zip')
        if not path.exists():
            tmp=path.with_suffix('.tmp')
            subprocess.run(['curl','-fsSL','--retry','2','--max-time','120',ROOT+name,'-o',str(tmp)],check=True)
            tmp.rename(path)
        pinned(path,h)
        goals=wanted[wanted['at'].dt.day==int(day)]
        # Maximum event timestamp strictly before each target. Break ties by
        # transaction time and update sequence. Scan all chunks, even if unsorted.
        best={}
        for df in pd.read_csv(path,chunksize=200000):
            for r in goals.itertuples(index=False):
                target=r.at.value//1000000
                x=df[(df.event_time<target)&(df.transaction_time<target)]
                if x.empty:
                    continue
                x=x.loc[x.event_time==x.event_time.max()].sort_values(['transaction_time','update_id'])
                b=x.iloc[-1].to_dict()
                key=(b['event_time'],b['transaction_time'],b['update_id'])
                if r.at in best and key<=best[r.at][0]:
                    continue
                best[r.at]=(key,dict(signal=r.signal,side=r.side,scheduled=r.at,minute=r.minute,
                                    age_ms=target-b['event_time'],**b))
        records.extend(record for _,record in best.values())
    if len(records)!=len(wanted):
        raise ValueError('missing quote')
    return pd.DataFrame(records).sort_values('scheduled')


def top(book):
    out=[]
    source=pd.read_csv('quotes_schedule.csv',parse_dates=['time']).set_index('time')
    for stamp,g in book.groupby('signal'):
        buy,sell=g.sort_values('scheduled').itertuples(index=False)
        if buy.side!='buy' or sell.side!='sell':
            raise ValueError('wrong side')
        a,b=buy.best_ask_price,sell.best_bid_price
        qty=1000/a
        enough=buy.best_ask_qty>=qty and sell.best_bid_qty>=qty
        z=dict(signal=stamp,qty=qty,ask_sufficient=buy.best_ask_qty>=qty,
               bid_sufficient=sell.best_bid_qty>=qty,covered=enough,
               buy_vs_open_bp=10000*(a/buy.minute-1),sell_vs_open_bp=10000*(1-b/sell.minute))
        f=sell.minute-buy.minute-(sell.minute+buy.minute)*.0007-source.loc[stamp,'r1_7']*buy.minute
        z['funding_per_unit']=f
        for bp in (7,14):
            z[f'quote_net{bp}']=qty*(b-a-f-(b+a)*bp/10000) if enough else None
            z[f'open_net{bp}']=1000*source.loc[stamp,f'r1_{bp}']
            if abs(z[f'open_net{bp}']-1000*(sell.minute-buy.minute-f-(sell.minute+buy.minute)*bp/10000)/buy.minute)>1e-8:
                raise ValueError('control mismatch')
        out.append(z)
    return pd.DataFrame(out)


def walk(levels,qty,buy):
    remaining=qty
    value=D(0)
    prior=None
    for i,(price,amount,*_) in enumerate(levels,1):
        p,q=D(price),D(amount)
        if min(p,q)<=0 or (prior is not None and (p<=prior if buy else p>=prior)):
            raise ValueError('invalid levels')
        prior=p
        used=min(q,remaining)
        value+=used*p*10
        remaining-=used
        if not remaining:
            return value,i
    raise ValueError('insufficient depth')


def okx():
    raw=pinned('../qt141-160/evidence_inputs.json','b69cfe896bf853adea28dd3b03ee76846f5535ae3e8cc9265aa877b8f0a3cdca')
    rows=[]
    for run,o in json.loads(raw)['observations'].items():
        r=o['algo']['raw']
        s=r['spec']
        book=r['book']
        if (s['instId']!='ALGO-USDT-SWAP' or D(s['ctVal'])*D(s['ctMult'])!=10 or D(s['lotSz'])!=1
            or r['signal'] is not None or not r['request']<=int(book['ts'])<=r['received']):
            raise ValueError('unexpected sample')
        ask,bid=D(book['asks'][0][0]),D(book['bids'][0][0])
        if ask<=bid:
            raise ValueError('crossed')
        for bp in (7,14):
            fee=D(bp)/10000
            qty=int(D(1000)//(10*ask))
            while qty:
                cost,n=walk(book['asks'],qty,True)
                if cost*(1+fee)<=1000:
                    break
                qty-=1
            if not qty:
                raise ValueError('no lot')
            sale,m=walk(book['bids'],qty,False)
            rows.append(dict(run=run,book_utc=pd.Timestamp(int(book['ts']),unit='ms'),ask=ask,bid=bid,
                            bp=bp,contracts=qty,buy_levels=n,sell_levels=m,buy=cost,sell=sale,
                            buy_slip_bp=10000*(cost/(qty*10*ask)-1),sell_slip_bp=10000*(1-sale/(qty*10*bid)),
                            net=sale-cost-(sale+cost)*fee))
    return pd.DataFrame(rows)


if __name__=='__main__':
    b=extract()
    if (b.best_ask_price<=b.best_bid_price).any() or (b.age_ms<=0).any():
        raise ValueError('quote order')
    b['spread_bp']=20000*(b.best_ask_price-b.best_bid_price)/(b.best_ask_price+b.best_bid_price)
    for name,d in [('book',b),('pairs',top(b)),('okx',okx())]:
        d.to_csv('quotes_'+name+'.csv',index=False,float_format='%.14g')
