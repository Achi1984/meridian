"""Normalize the same daily-open and previous-turnover inputs as TS41."""
import sys,hashlib
from concurrent.futures import ThreadPoolExecutor
from replay import *
from retrieve import fetch

def prepare(cache):
    records=[]
    lookup=[]
    for s in (ROOT/'symbols.txt').read_text().splitlines():
        if s=='GAIBUSDT':
            lookup.append((s,0,'PENDING_TRADING.no_archive.invalid_status_-1122'))
            continue
        content=(cache/(s+'.json')).read_bytes()
        rows=json.loads(content)
        lookup.append((s,len(rows),hashlib.sha256(content).hexdigest()))
        for r in rows:
            t=int(r[0])
            if not (t%D==0 and int(r[6])==t+D-1 and T<=t<=END):raise ValueError(s)
            if int(r[8])==0:
                if float(r[7])!=0:raise ValueError(s)
                continue
            o,h,l,c=map(float,r[1:5])
            if not (0<l<=min(o,c)<=max(o,c)<=h and float(r[7])>0):raise ValueError(s)
            records.append((t,s,o,float(r[7])))
    print('observations',len(records))
    df=pd.DataFrame(records,columns=['date','symbol','opens','turnover'])
    df.date=pd.to_datetime(df.date,unit='ms',utc=True)
    for k,index in [('opens',DATES),('turnover',DATES[67:118])]:
        m=df.pivot(index='date',columns='symbol',values=k).reindex(index=index,columns=[s for s,n,h in lookup])
        m.to_csv(ROOT/(k+'.csv.gz'),compression={'method':'gzip','mtime':0})
    pd.DataFrame(lookup,columns=['symbol','rows','sha256']).to_csv(ROOT/'responses.csv',index=False)
    picks=choose(*read_panel())
    picks.to_csv(ROOT/'picks.csv',index=False)
    print(picks.to_string(index=False),flush=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda s: fetch(s,cache,True),sorted(set(picks.loc[picks.entry<=DATES[-1]-7*DAY,'symbol']))))
if __name__=='__main__':
    prepare(Path(sys.argv[1]))
