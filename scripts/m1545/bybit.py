"""Reconstruct settled closes from Bybit public trade files, UTC."""
import csv,gzip,io,json,urllib.request
from datetime import datetime,timedelta,timezone
from concurrent.futures import ThreadPoolExecutor

def collect(item):
    c,d,h=item
    assert c.isalnum() and c.endswith('USDT')
    t=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)+timedelta(hours=int(h))
    result={}
    states={}
    for day in sorted({(t-timedelta(hours=i)).date() for i in range(1,11)}):
        assert str(day)<'2026-12-01'
        url=f'https://public.bybit.com/trading/{c}/{c}{day}.csv.gz'
        try:
            with urllib.request.urlopen(url,timeout=45) as src:
                rows=csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=src)))
                daily={}
                for x in rows:
                    ts=float(x['timestamp'])
                    if not t.timestamp()-36000<=ts<t.timestamp():continue
                    k=int(ts//900)*900000
                    if k not in daily or ts>=daily[k][0]:daily[k]=(ts,x['price'])
                result.update({k:v[1] for k,v in daily.items()})
                states[str(day)]='read'
        except Exception as e:states[str(day)]=str(getattr(e,'code',type(e).__name__))
    return [c,result,states]

if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool,open('part4.jsonl','w') as f:
        for x in pool.map(collect,list(csv.reader(open('jobs.csv')))[1:]):print(json.dumps(x),file=f)
