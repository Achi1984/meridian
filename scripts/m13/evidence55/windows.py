"""Prior hour trade activity at each model fill. Zero price impact is not assumed."""
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor
import csv,urllib.request,urllib.error,urllib.parse,hashlib
from archive import parse


def fetch(row):
    c,d,minute,leg=row
    when=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)+timedelta(minutes=int(minute))
    if not ('2021-12-01'<=d and when.date().isoformat()<'2026-12-01' and c.isalnum() and c.endswith('USDT')):
        raise ValueError('scope')
    inst=c[:-4]+'-USDT-SWAP'
    start=int(when.timestamp()*1000)
    local=when+timedelta(hours=8)
    days=sorted({(local-timedelta(seconds=i)).date().isoformat() for i in [1,3600]})
    totals=[0]*4
    hashes=[]
    try:
        for day in days:
            url='https://static.okx.com/cdn/okex/traderecords/trades/daily/'+day.replace('-','')+'/'+urllib.parse.quote(inst)+'-trades-'+day+'.zip'
            with urllib.request.urlopen(url,timeout=18) as res:
                payload=res.read(80_000_001)
            if len(payload)>80_000_000: raise ValueError('oversize')
            hashes.append(hashlib.sha256(payload).hexdigest())
            result=parse(payload,inst,start)
            totals=[x+y for x,y in zip(totals,result[1:])]
        return [*row,'observed' if totals[0] else 'no_prints',*totals,' '.join(hashes)]
    except urllib.error.HTTPError as e:
        status='http_'+str(e.code)
    except Exception as e:
        status=type(e).__name__
    return [*row,status,'','','','',' '.join(hashes)]


if __name__=='__main__':
    with open('jobs.csv') as f: rows=list(csv.reader(f))
    with open('windows.csv','w') as f,ThreadPoolExecutor(4) as pool:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['coin','day','minute','leg','status','prints','active_minutes','contracts','price_contracts','sha256'])
        out.writerows(pool.map(fetch,rows))
