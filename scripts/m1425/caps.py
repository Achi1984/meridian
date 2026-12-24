"""Public historical market cap tables, final Sunday at least one full day before each month."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json,re,time
from urllib.request import Request,urlopen


def fetch(t):
    dt=datetime.fromtimestamp(t/1000,timezone.utc)-timedelta(days=2)
    d=(dt-timedelta(days=(dt.weekday()+1)%7)).strftime('%Y%m%d')
    url='https://coinmarketcap.com/historical/'+d+'/'
    with urlopen(Request(url,headers={'User-Agent':'Meridian-Research/1.0'}),timeout=25) as f:
        html=f.read(8000000).decode()
    tables=[]
    def visit(x):
        if isinstance(x,str) and x.startswith(('{','[')) and 'dateAdded' in x:
            visit(json.loads(x))
        elif isinstance(x,dict):
            for v in x.values():
                visit(v)
        elif isinstance(x,list):
            if len(x)>=100 and isinstance(x[0],dict) and 'dateAdded' in x[0]:
                tables.append(x)
            else:
                for v in x: visit(v)
    for s in re.findall(r'<script[^>]+type="application/json"[^>]*>(.*?)</script>',html,re.S):
        if 'dateAdded' in s:
            visit(json.loads(s))
    if not tables: raise ValueError('no public table '+d)
    rows=tables[0]
    print(d,len(rows))
    out=[]
    for r in rows:
        quote=r.get('quote',{}).get('USD',{}) or next((q for q in r.get('quotes',[]) if q.get('name')=='USD'),{})
        mc=quote.get('marketCap',quote.get('market_cap',r.get('marketCap')))
        if r['lastUpdated'][:10].replace('-','')!=d: raise ValueError('date '+str(r['lastUpdated']))
        out.append([r['cmcRank'],r['symbol'],r['slug'],r['dateAdded'][:10],round(mc) if mc else None])

    if not out[0][-1]: raise ValueError('missing cap '+str(rows[0])[:950])
    return dict(date=d,source=url,rows=out)

def weekly(i):
    day=datetime(2024,12,22,tzinfo=timezone.utc)+timedelta(weeks=i)
    if day.year>=2027:
        raise ValueError('reserved')
    for j in range(2):
        try:
            table=fetch(int((day+timedelta(days=2)).timestamp()*1000))
            basket=sorted([r for r in table['rows'] if r[4] and r[4]>0],key=lambda r:-r[4])[:100]
            if len(basket)!=100 or basket[0][1]!='BTC' or len(set(r[2] for r in basket))!=100:
                raise ValueError('basket')
            return [table['date'],basket[0][4],sum(r[4] for r in basket)]
        except Exception as exc:
            err=str(exc)[:65]
            time.sleep(1+j)
    print(day,err)
    return [day.strftime('%Y%m%d'),'','']


if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    import csv
    with ThreadPoolExecutor(4) as pool,open('caps.csv','w') as f:
        csv.writer(f).writerows(pool.map(weekly,range(102)))
