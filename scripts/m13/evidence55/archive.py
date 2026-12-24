"""Public historical OKX daily tapes, no keys. Dates indexed UTC+8."""
import csv, io, zipfile, math, hashlib, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

def parse(payload,inst,start):
    total=weighted=0.
    trades=0
    ticks=set()
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        member,=z.infolist()
        if member.file_size>600_000_000:
            raise ValueError('oversize')
        with z.open(member) as f:
            rows=csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig'))
            keys=[v.split('/')[0].strip() for v in next(rows)]
            t,p,q=[keys.index(k) for k in ['created_time','price','size']]
            name=keys.index('instrument_name') if 'instrument_name' in keys else None
            for r in rows:
                if not r: continue
                stamp=int(r[t])
                if start-3600000<=stamp<start:
                    if name is not None and r[name]!=inst: raise ValueError('instrument')
                    price,qty=float(r[p]),float(r[q])
                    if not (0<price<math.inf and 0<qty<math.inf): raise ValueError('value')
                    total+=qty
                    weighted+=price*qty
                    trades+=1
                    ticks.add(stamp//60000)
    return ('observed' if trades else 'no_prints',trades,len(ticks),total,weighted)

def probe(row):
    c,d,_=row
    if not ('2021-12-01'<=d<'2026-12-01' and c.endswith('USDT') and c.isalnum()):
        raise ValueError('scope')
    start=int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()*1000)
    inst=c[:-4]+'-USDT-SWAP'
    url='https://static.okx.com/cdn/okex/traderecords/trades/daily/'+d.replace('-','')+'/'+urllib.parse.quote(inst)+'-trades-'+d+'.zip'
    digest=''
    try:
        with urllib.request.urlopen(url,timeout=18) as res:
            payload=res.read(80_000_001)
        digest=hashlib.sha256(payload).hexdigest()
        if len(payload)>80_000_000: raise ValueError('oversize')
        return [c,d,*parse(payload,inst,start),digest]
    except urllib.error.HTTPError as e:
        status='http_'+str(e.code)
    except Exception as e:
        status=type(e).__name__
    return [c,d,status,'','','','',digest]

if __name__=='__main__':
    with open('../seven/jobs.csv') as f:
        rows=list(csv.reader(f))
    with open('prints.csv','w') as f,ThreadPoolExecutor(4) as pool:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['coin','day','status','prints','active_minutes','contracts','price_contracts','sha256'])
        for r in pool.map(probe,rows):
            out.writerow(r)
