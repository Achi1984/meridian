"""Public historical market cap tables, final Sunday at least one full day before each month."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json,re,time
from urllib.request import Request,urlopen
from data108 import DATES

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
    print(d,len(rows),list(rows[0]),str(rows[0].get('quote'))[:100])
    out=[]
    for r in rows:
        quote=r.get('quote',{}).get('USD',{}) or next((q for q in r.get('quotes',[]) if q.get('name')=='USD'),{})
        mc=quote.get('marketCap',quote.get('market_cap',r.get('marketCap')))
        if r['lastUpdated'][:10].replace('-','')!=d: raise ValueError('date '+str(r['lastUpdated']))
        out.append([r['cmcRank'],r['symbol'],r['slug'],r['dateAdded'][:10],round(mc) if mc else None])
    print(out[:2])
    if not out[0][-1]: raise ValueError('missing cap '+str(rows[0])[:950])
    return dict(date=d,source=url,rows=out)

if __name__=='__main__':
    folder=Path('caps')
    folder.mkdir(exist_ok=True)
    data={}
    for t in DATES[1:25]:
        for attempt in range(3):
            try:
                data[t]=fetch(t)
                break
            except OSError:
                if attempt==2: raise
                time.sleep(3)
        time.sleep(1)
    (folder/'tables.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
