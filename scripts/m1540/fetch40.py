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
        rows=[[x['event_time'],x['received_time'],x['side']] for x in data.to_pylist() if x['symbol']==c]
        return ['hft',c,str(t),rows]
    except Exception as e:return ['hft',c,str(t),type(e).__name__+':'+str(e)[:90]]

if __name__=='__main__':
    hours=set()
    for c,d,h in list(csv.reader(open('jobs.csv')))[1:]:
        assert c.isalnum() and c.endswith('USDT')
        for i in [h0-j for h0 in (-3,-24,-48) for j in (1,2,3)]:
            t=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)+timedelta(hours=int(h)+i)
            assert str(t.date())<'2026-12-01'
            if str(t.date())>='2025-06-28':hours.add((c,t))
    with open('liq0.jsonl','w') as f,ThreadPoolExecutor(4) as pool:
        assert len(hours)<=54
        for x in pool.map(hourly,sorted(hours)):print(json.dumps(x),file=f,flush=True)
