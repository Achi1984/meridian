"""May 2026 USD-M archive and market context, same WT240 checks."""
from datetime import datetime,timezone
import sys,time,hashlib,io,json
from pathlib import Path
from urllib.request import urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wt90'))
from history import stamp, BAR, f, _month, index, SHIFT

H=3600000
BASE='https://api.cryptohftdata.com/download?file=binance_futures/'
def fetch(s,selected=None):
    assert s in ("SOL","LINK","AVAX")
    START=stamp(2026,5,2)
    count=504
    import pyarrow.parquet as pq
    files={}
    for i in (range(count) if selected is None else selected):
        key=datetime.fromtimestamp((START+i*H)/1000,timezone.utc).strftime(f'%Y-%m-%d/%H/{s}USDT_liquidations.parquet')
        now=time.monotonic()
        try:
            with urlopen(BASE+key,timeout=18) as res: raw=res.read(2000001)
            digest=hashlib.sha256(raw).hexdigest()
            if len(raw)>2000000:raise ValueError('file size')
            if raw[:4]==bytes.fromhex('28b52ffd'):
                import zstandard
                with zstandard.ZstdDecompressor(max_window_size=32768).stream_reader(raw) as stream:
                    raw=stream.read(16000001)
            if raw[:4]!=b'PAR1' or len(raw)>16000000:raise ValueError(('invalid format',raw[:6].hex()))
            if i<2:print(pq.ParquetFile(io.BytesIO(raw)).schema_arrow)
            cols=['symbol','trade_time','event_time','received_time','side','order_status','average_price','filled_quantity']
            tab=pq.read_table(io.BytesIO(raw),columns=cols)
            rows=[]
            for x in tab.to_pylist():
                if x['symbol']!=s+'USDT' or x['side'] not in ('BUY','SELL'):raise ValueError('identity')
                t,e,a=map(int,(x['trade_time'],x['event_time'],x['received_time']))
                if x['order_status']=='EXPIRED' and float(x['filled_quantity'])==0:continue
                if x['order_status'] not in ('FILLED','EXPIRED'):raise ValueError('status')
                if not all(0<float(x[k])<float('inf') for k in ('average_price','filled_quantity')):raise ValueError('value')
                if not (START+i*H<=a//1000000<START+(i+1)*H):raise ValueError('hour')
                if max(abs(a//1000000-k) for k in (t,e))>H:raise ValueError('clock')
                rows.append([t,e,a//1000000,1 if x['side']=='BUY' else -1,float(x['average_price'])*float(x['filled_quantity'])])
            files[i]=[digest,rows]
            print('HOUR',i,len(rows))
        except Exception as exc:
            files[i]=[None,str(exc)]
            print('HOUR',i,str(exc)[:160])
            if getattr(exc,'code',0) in (401,403,429):break
        time.sleep(max(0,1.04+now-time.monotonic()))
    return files

def context(s):
    origin=stamp(2026,5)
    _,bars,g,r,files=_month((s,(2026,5),(2026,6)))
    _,btc,_,_,extra=_month(('BTC',(2026,5),(2026,6)))
    files.update(extra)
    u=f.source(s+'USDT',5,'15m')
    old=files[u]
    quote={index(f.ms(x[0]))-index(origin):float(x[7]) for x in f.rows(u,files)}
    assert files[u]==old and len(quote)==len(bars)==2976
    oi={}
    for day in range(2,24):
        _,v,h,err=f._daily((s,stamp(2026,5,day)))
        if err:raise ValueError(err)
        files.update(h)
        oi.update({i+SHIFT-index(origin):val for i,val in v.items()})
    return dict(bars=bars,btc=[x[3] for x in btc],oi=oi,quote=quote,files=files,
                rates={i-index(origin):x for i,x in r.items()},
                gaps=[index(t)-index(origin) for t in f.gaps(g,origin,stamp(2026,6))])

if __name__=='__main__':
    s=sys.argv[1]
    if sys.argv[2]=='archive':value=fetch(s)
    else:value=context(s)
    Path(s+sys.argv[2]+'.json').write_text(json.dumps(value,separators=(',',':')))
