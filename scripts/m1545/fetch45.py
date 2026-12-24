"""Public historical snapshots for the predeclared windows only."""
import csv,io,json,time,zipfile,urllib.request,urllib.parse
from datetime import datetime,timedelta,timezone
from concurrent.futures import ThreadPoolExecutor
import pyarrow.parquet as pq

def fetch(url):
    try:
        with urllib.request.urlopen(url,timeout=12) as res:return res.read()
    except Exception as e:return str(getattr(e,'code',type(e).__name__))

def hourly(key):
    c,t=key
    path=f'binance_futures/{t:%Y-%m-%d/%H}/{c}_liquidations.parquet'
    raw=fetch('https://api.cryptohftdata.com/v1/download?file='+urllib.parse.quote(path))
    if isinstance(raw,str):return ['hft',c,str(t),raw]
    try:
        if raw[:4]==bytes.fromhex('28b52ffd'):
            import zstandard
            raw=zstandard.ZstdDecompressor().decompress(raw,max_output_size=16000000)
        if raw[:4]!=b'PAR1':return ['hft',c,str(t),'format:'+raw[:8].hex()+':'+str(len(raw))]
        data=pq.ParquetFile(io.BytesIO(raw)).read()
        rows=[[x['event_time'],x['received_time'],x["side"],x["filled_quantity"],x["average_price"]] for x in data.to_pylist() if x['symbol']==c]
        return ['hft',c,str(t),rows]
    except Exception as e:return ['hft',c,str(t),type(e).__name__+':'+str(e)[:90]]

import sys
def daily(c,d,kind):
    p='klines' if kind=='15m' else 'metrics'
    key=f'{p}/{c}/'+('15m/' if p=='klines' else '')+f'{c}-{kind}-{d}.zip'
    for i in range(3):
        data=fetch('https://data.binance.vision/data/futures/um/daily/'+urllib.parse.quote(key))
        if not isinstance(data,str):
            lines=zipfile.ZipFile(io.BytesIO(data))
            a=lines.read(lines.namelist()[0]).decode('utf-8-sig').splitlines()
            if p=='metrics':return {r['create_time']:r['sum_open_interest'] for r in csv.DictReader(a) if r['create_time'][14:16] in ('00','15','30','45')}
            return {r[0]:[r[1],r[4],r[7],r[10]] for r in csv.reader(a) if r[0].isdigit()}
        if data=='404':break
        time.sleep(1)
    return {}

def collect(item):
    c,d=item
    assert c.isalnum() and c.endswith('USDT') and d<'2026-11-25'
    t=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)
    prices={}
    oi={}
    by={}
    for i in (-2,-1):
        prices.update(daily(c,(t+timedelta(days=i)).date(),'15m'))
    if c in alerts:
        h=alerts[c]
        for j in range((h-10)//24,(h+3)//24+1):
            day=(t+timedelta(days=j)).date()
            prices.update(daily(c,day,'15m'))
            oi.update(daily(c,day,'metrics'))
        start=int((t+timedelta(hours=h-10)).timestamp()*1000)
        url=f'https://api.bybit.com/v5/market/kline?category=linear&symbol={c}&interval=15&start={start}&end={start+13*3600000-1}&limit=60'
        out=fetch(url)
        if isinstance(out,str):by=out
        else:
            try:by={x[0]:x[4] for x in json.loads(out)['result']['list']}
            except Exception:by='bad_response'
    return ['market',c,d,prices,oi,by]

if __name__=='__main__':
    i=int(sys.argv[1])
    alerts={c:int(h) for c,d,h in list(csv.reader(open('jobs.csv')))[1:]}
    universe=list(csv.reader(open('universe.csv')))[1:]
    with open(f'part{i}.jsonl','w') as f,ThreadPoolExecutor(4) as pool:
        for x in pool.map(collect,universe[i::4]):print(json.dumps(x),file=f)
        if i==0:
            hours=[]
            for c,d in universe:
                if c in alerts and d>='2025-06-28':
                    t=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)+timedelta(hours=alerts[c])
                    hours.extend((c,t+timedelta(hours=k)) for k in range(-6,3))
            assert len(hours)==54
            for x in pool.map(hourly,hours):print(json.dumps(x),file=f)
