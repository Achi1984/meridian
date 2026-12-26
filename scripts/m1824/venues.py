"""M18.24 UTC quotation audit on the pre-existing sample of first-of-month trades.
Quotes are observations after time zero. They are never used as trade filters.
"""
import datetime as dt
from zoneinfo import ZoneInfo
import csv,gzip,urllib.request,urllib.error,math,io
import concurrent.futures as cf
import time,os
def guard():
    if dt.datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit
def inputs(name):
    guard()
    with open(name) as f:return list(csv.DictReader(f))
def universe():
    trades=[r for r in inputs('../m1823/ledger.csv') if r['rule']=='1' and r['hedge']=='0' and r['c']=='1']
    assert len(trades)==853
    events={r['id']:r for r in inputs('../v44/events18.csv')}
    selected=[(events[r['id']],r) for r in trades if events[r['id']]['day'].endswith('-01')]
    assert len(selected)==31
    for v in ['binance-futures','bybit','okex-swap']:
        for e,r in selected:
            yield v,e['day'],e['c'],int(e['band']),int(e['id']),float(r['amt'])
def observe(row):
    v,d,c,b,i,amt=row
    assert '2021-12-01'<=d<='2026-11-24' and c.endswith('USDT')
    symbol=c if v!='okex-swap' else c[:-4]+'-USDT-SWAP'
    base='https://datasets.tardis.dev/v1/'+v+'/quotes/'+d.replace('-','/')+'/'+symbol+'.csv.gz'
    us=int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp()*1e6)
    result={'venue':v,'day':d,'symbol':symbol,'band':b,'id':i,'nominal':round(amt,6),'status':'unavailable'}
    for attempt in range(2):
        guard()
        try:
            with urllib.request.urlopen(base,timeout=22) as response:
                guard()
                with gzip.GzipFile(fileobj=response) as gz:
                    for tick in csv.DictReader(io.TextIOWrapper(gz,encoding='utf8')):
                        guard()
                        if tick['symbol']!=symbol or tick['exchange']!=v:raise ValueError('identifier')
                        t=int(tick['timestamp']);l=int(tick['local_timestamp'])
                        if t<us or l<us:continue
                        if max(t,l)>=us+60000000:
                            result['status']='late'
                            return result
                        try:
                            ask,bid,size=[float(tick[k]) for k in ('ask_price','bid_price','bid_amount')]
                        except ValueError:continue
                        if not (math.isfinite(ask+bid+size) and ask>=bid>0 and size>0):continue
                        result.update(status='quote',exchange_ms=(t-us)/1000,local_ms=(l-us)/1000,bid=bid,ask=ask,bid_amount=size,spread_bp=round((ask-bid)*20000/(ask+bid),6))
                        return result
                    result['status']='empty'
                    return result
        except urllib.error.HTTPError as ex:
            result['status']='http'+str(ex.code)
            if ex.code<500:return result
        except Exception as ex:result['status']=type(ex).__name__
        if attempt==0:time.sleep(1)
    return result
def quotes():
    guard()
    rows=list(universe())
    with cf.ThreadPoolExecutor(12) as pool:
        jobs={pool.submit(observe,r) for r in rows}
        out=[]
        for future in cf.as_completed(jobs):
            out.append(future.result())
            if len(out)%10==0:print(len(out),flush=True)
    guard()
    with open('venues.csv','w') as f:
        writer=csv.DictWriter(f,fieldnames='venue day symbol band id nominal status exchange_ms local_ms bid ask bid_amount spread_bp'.split())
        writer.writeheader()
        writer.writerows(sorted(out,key=lambda r:(r['venue'],r['day'],r['id'])))

def okx_snapshot(row):
    from zipfile import ZipFile
    e=row
    symbol=e['c'][:-4]+'-USDT-SWAP'
    d=e['day']
    assert '2021-12-01'<=d<='2026-11-24'
    start=int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp()*1000)
    url=f"https://static.okx.com/cdn/okex/traderecords/trades/daily/{d.replace('-','')}/{symbol}-trades-{d}.zip"
    guard()
    try:
        with urllib.request.urlopen(url,timeout=18) as reply:
            guard()
            data=reply.read(32000001)
            if len(data)>32000000:return ('large',)
        guard()
        with ZipFile(io.BytesIO(data)) as archive:
            guard()
            seen=0
            opens=[None,None]
            with archive.open(archive.namelist()[0]) as src:
                for line in src:
                    cols=line.rstrip().split(b',')
                    if len(cols)<6 or not cols[-1].isdigit():continue
                    delta=int(cols[-1])-start
                    if 0<=delta<60000 or 3600000<=delta<3660000:
                        if cols[0].decode()!=symbol:return ('invalid',)
                        k=delta//3600000
                        if opens[k] is None or delta<opens[k][0]:opens[k]=(delta,float(cols[3]))
                        if k==0:seen+=1
                if not all(opens):return ('missing',)
                return ('matched',seen,opens[0][0]/1000,opens[1][1]/opens[0][1]-1)
    except urllib.error.HTTPError as ex:return (str(ex.code),)
    except Exception as ex:return (type(ex).__name__,)
def audit_okx():
    from collections import Counter
    from statistics import median,mean
    panel=inputs('micro.csv')
    assert len(panel)==80
    raw={x['id']:float(x['raw1']) for x in inputs('../m1823/squeeze.csv')}
    with cf.ThreadPoolExecutor(12) as pool:
        out=list(pool.map(okx_snapshot,panel))
    print(Counter(x[0] for x in out))
    for phase in ('0','1','all'):
        for band in ('0','1','2','3','all'):
            pairs=[(x,raw[p['id']]) for p,x in zip(panel,out) if (phase=='all' or phase==p['b']) and (band=='all' or band==p['band']) and x[0]=='matched']
            if pairs:
                print(phase,band,len(pairs),median(x[1] for x,r in pairs),median(x[2] for x,r in pairs),mean(x[3] for x,r in pairs),mean(r for x,r in pairs),median(abs(x[3]-r) for x,r in pairs),sum((x[3]>0)==(r>0) for x,r in pairs))
if __name__=='__main__':
    import sys
    guard()
    if '--okx' in sys.argv:audit_okx()
    else:quotes()
