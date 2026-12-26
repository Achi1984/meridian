"""M18.24 historical exchange observations. No private URLs or exchange writes."""
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from hashlib import sha256
from pathlib import Path
import io,csv,subprocess,zipfile,urllib.parse,threading,concurrent.futures as cf
import pandas as pd,numpy as np
def check():
    if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)

def sample():
    check()
    ledger=pd.read_csv('../m1823/ledger.csv',usecols=['id','hedge','b','c','rule','amt']).query('hedge==0 and c==1 and rule==1').drop(columns='c')
    check()
    e=pd.read_csv('../v44/events18.csv',usecols=['id','c','day','band','gone'])
    q=ledger.merge(e,on='id',validate='1:1')
    q['key']=q.id.map(lambda i:sha256(str(i).encode('ascii')).hexdigest())
    q=q.sort_values('key').groupby(['b','band']).head(10)
    assert len(q)==80 and q.groupby(['b','band']).size().eq(10).all()
    return q
pause=threading.Event()
def fetch(c,d,kind='klines',partial=False):
    check();assert '2021-12-01'<=d<='2026-11-30'
    key='1m' if kind=='klines' else kind
    rel=f'{kind}/{c}/'+('1m/' if kind=='klines' else '')+f'{c}-{key}-{d}.zip'
    path='https://data.binance.vision/data/futures/um/daily/'+urllib.parse.quote(rel)
    if pause.is_set():return 429,b''
    check()
    r=subprocess.run(['curl','-Ls','--max-time','20','-w','%{http_code}',*(['-r','0-131071'] if partial else []),path],capture_output=True)
    s=int(r.stdout[-3:] or '0');b=r.stdout[:-3]
    if s==429:pause.set()
    return s,b
import zlib,struct
def records(raw):
    check();assert raw.startswith(b'PK\x03\x04')
    a,b=struct.unpack_from('<HH',raw,26);assert int.from_bytes(raw[8:10],'little')==8
    txt=zlib.decompressobj(-15).decompress(raw[30+a+b:],3000000)
    return list(csv.reader(io.StringIO(txt[:txt.rfind(b'\n')].decode())))
def job(args):
    r,kind=args; check()
    c=r.c;d=r.day;event=int(pd.Timestamp(d,tz='UTC').timestamp()*1000)
    if kind=='exit':
        event+=60000*r.St
        d=pd.Timestamp(event,unit='ms').strftime('%Y-%m-%d')
    name='klines' if kind=='exit' else kind
    s,b=fetch(c,d,name,kind in ('bookTicker','aggTrades'))
    out={'id':r.id,kind+'_http':s}
    if s not in (200,206):return out
    out[kind+'_sha']=sha256(b).hexdigest()
    check()
    try:
        if s==206: rows=records(b)
        else:
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                check()
                rows=list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))
        if name=='klines':
            f=next(i for i in rows if i[0].isdigit() and int(i[0])==event)
            vol=float(f[7]);count=int(f[8]);price=float(f[1])
            out.update({kind+'_vol':vol,kind+'_count':count,kind+'_price':price,kind+'_buy':float(f[10])})
        elif kind=='bookDepth':
            quotes=[(int(datetime.strptime(i[0],'%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp()*1000)-event,float(i[3])) for i in rows if i[0][:4].isdigit() and float(i[1])==-1]
            dt,notional=min((q for q in quotes if q[0]>=0),key=lambda q:q[0])
            out.update(depth_dt=dt,depth_usdt=notional)
        elif kind=='bookTicker':
            quotes=[(int(i[6])-event,float(i[1]),float(i[2]),float(i[3]),float(i[4])) for i in rows if i[0].isdigit() and float(i[3])>=float(i[1])>0]
            dt,bid,bqty,ask,aqty=min((q for q in quotes if q[0]>=0),key=lambda q:q[0])
            out.update(ticker_dt=dt,bid=bid,bid_usdt=bid*bqty,ask=ask,ask_usdt=ask*aqty,spread=20000*(ask-bid)/(ask+bid))
        else:
            tape=[(int(i[5])-event,float(i[1]),float(i[2]),i[6].lower()=='true') for i in rows if i[0].isdigit()]
            first=min((q for q in tape if q[0]>=0),key=lambda q:q[0])
            out.update(first_dt=first[0],first_price=first[1])
            sale=[q for q in tape if q[0]>=0 and q[3]]
            if sale:
                a=min(sale,key=lambda q:q[0])
                out.update(first_sell_dt=a[0],first_sell_price=a[1],first_sell_amt=a[1]*a[2])
    except Exception as e:out[kind+'_problem']=type(e).__name__
    return out

def run():
    x=sample()
    check()
    raw=pd.read_pickle('../v44/data')
    x=x.merge(raw[raw.h==120][['id','St','Sj','open','Sfill','fee','vol','liq']].loc[:,lambda a:~a.columns.duplicated()],on='id',validate='1:1')
    x['St']=x.St.astype(int)
    assert len(x)==80
    jobs=[(r,k) for k in ['klines','bookDepth','bookTicker','aggTrades','exit'] for r in x.itertuples()]
    data={}
    with cf.ThreadPoolExecutor(20) as pool:
        for i,z in enumerate(cf.as_completed([pool.submit(job,j) for j in jobs])):
            check();v=z.result()
            data.setdefault(v['id'],{}).update(v)
            if (i+1)%40==0:
                q=x.merge(pd.DataFrame(list(data.values())),on='id',how='left')
                check();q.to_csv('micro.csv',index=False)
                print(i+1,datetime.now(ZoneInfo('Europe/Vienna')).time(),pause.is_set(),flush=True)

def prior(r):
    check();t=pd.Timestamp(r.day,tz='UTC')
    d=(t-pd.Timedelta(days=1)).strftime('%Y-%m-%d')
    s,b=fetch(r.c,d,'bookDepth')
    out=dict(id=r.id,prior_http=s)
    if s!=200:return out
    out['prior_sha']=sha256(b).hexdigest()
    check()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        check()
        rows=list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))
    entries=[i for i in rows if i[0].startswith(d) and float(i[1])==-1]
    if entries:
        last=max(entries,key=lambda i:i[0])
        out.update(prior_ms=int((t-pd.Timestamp(last[0],tz='UTC')).total_seconds()*1000),prior_usdt=float(last[3]))
    return out

def more():
    check()
    x=sample()
    with cf.ThreadPoolExecutor(12) as pool:
        rows=list(pool.map(prior,x.itertuples()))
    return pd.DataFrame(rows)

def summary(x):
    assert len(x)==80 and x.id.nunique()==80
    assert np.allclose(x.open,x.klines_price,rtol=1e-5,atol=0.0)
    x['share_pct']=100*x.amt/x.klines_vol
    x['share_sells_pct']=100*x.amt/(x.klines_vol-x.klines_buy)
    x['exit_pct']=100*x.amt*np.where(x.Sj<x.St,.5,1.)*x.exit_price/x.open/x.exit_vol
    x['impact_bp']=10000*x.vol*np.sqrt(100/x.liq)
    x['roll_bp']=((x.fee-.001)*10000-x.impact_bp).clip(lower=0)
    x['sell_gap_bp']=(1-x.first_sell_price/x.open)*10000
    x['spread_1m_bp']=x.spread.where(x.ticker_dt<60000)
    x['prior_1m']=x.prior_usdt.where(x.prior_ms<=60000)
    x['bid_gap_bp']=((1-x.bid/x.open)*10000).where(x.ticker_dt<60000)
    x['fit_bid']=(x.amt<=x.bid_usdt).where(x.ticker_dt<60000)
    return x.sort_values('key')

if __name__=='__main__':
    check();run()
    prior_data=more()
    check();x=pd.read_csv('micro.csv',float_precision='round_trip')
    out=summary(prior_data.merge(x,on='id',validate='1:1'))
    check();out.to_csv('micro.csv',index=False)
