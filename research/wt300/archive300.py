"""UTC SOLUSDT monthly archive partition, same WT240 checks."""
from datetime import datetime,timezone
import sys,time,hashlib,io,json
from pathlib import Path
from urllib.request import urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wt180'))
from run import stamp

H=3600000
BASE='https://api.cryptohftdata.com/download?file=binance_futures/'
def fetch(month):
    assert month in (6,7,8,9)
    START=stamp(2026,month)
    count=(stamp(2026,month+1)-START)//H
    import pyarrow.parquet as pq
    files={}
    for i in range(count):
        key=datetime.fromtimestamp((START+i*H)/1000,timezone.utc).strftime('%Y-%m-%d/%H/SOLUSDT_liquidations.parquet')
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
                if x['symbol']!='SOLUSDT' or x['side'] not in ('BUY','SELL'):raise ValueError('identity')
                t,e,a=map(int,(x['trade_time'],x['event_time'],x['received_time']))
                if x['order_status']=='EXPIRED' and float(x['filled_quantity'])==0:continue
                if x['order_status'] not in ('FILLED','EXPIRED'):raise ValueError('status')
                if not all(0<float(x[k])<float('inf') for k in ('average_price','filled_quantity')):raise ValueError('value')
                if not (START+i*H<=a//1000000<START+(i+1)*H):raise ValueError('hour')
                if max(abs(a//1000000-k) for k in (t,e))>H:raise ValueError('clock')
                rows.append([t,e,a//1000000,1 if x['side']=='BUY' else -1])
            files[i]=[digest,rows]
            print('HOUR',i,len(rows))
        except Exception as exc:
            files[i]=[None,str(exc)]
            print('HOUR',i,str(exc)[:160])
            if getattr(exc,'code',0) in (401,403,429) or i>=4 and not any(v[0] for v in files.values()):break
        time.sleep(max(0,1.04+now-time.monotonic()))
    Path(f'hours{month}.json').write_text(json.dumps(files,separators=(',',':')))
if __name__=='__main__':fetch(int(sys.argv[1]))
