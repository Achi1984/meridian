"""Public historical market cap tables, final Sunday at least one full day before each month."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json,re,time
from urllib.request import Request,urlopen
from data108 import DATES,SKIP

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
    print(out[:2])
    if not out[0][-1]: raise ValueError('missing cap '+str(rows[0])[:950])
    return dict(date=d,source=url,rows=out)

def select(data):
    result={}
    for t in DATES[1:25]:
        table=data[str(t)]
        assert datetime.strptime(table['date'],'%Y%m%d').replace(tzinfo=timezone.utc).timestamp()*1000+86400000<t
        members={}
        for rank,c,slug,added,mc in sorted(table['rows'],key=lambda x:-(x[4] or 0)):
            c=c.upper()
            if c in SKIP or c in {'RLUSD','GRAM'} or not c.isascii() or not c.isalnum() or not mc:
                continue
            c={'BONK':'1000BONK','FLOKI':'1000FLOKI','RAY':'RAYSOL'}.get(c,c)
            if c in members: raise ValueError('duplicate cap symbol '+c)
            members[c]=[rank,slug,added,mc]
            if len(members)==50: break
        if len(members)!=50: raise ValueError('short table')
        result[t]=dict(date=table['date'],source=table['source'],members=members)
    return result

if __name__=='__main__':
    folder=Path('caps')
    folder.mkdir(exist_ok=True)
    data={}
    for t in DATES[1:25]:
        for attempt in range(3):
            try:
                data[str(t)]=fetch(t)
                break
            except OSError:
                if attempt==2: raise
                time.sleep(3)
        time.sleep(1)
    (folder/'cap50.json').write_text(json.dumps(select(data),separators=(',',':'))+'\n')
