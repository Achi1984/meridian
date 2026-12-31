"""Store only the raw funding records held by a completed basket."""
from replay import *
import sys

def normalize(cache):
    picks=pd.read_csv(ROOT/'picks.csv',parse_dates=['entry'])
    rows=[]
    for s,g in picks[picks.entry<DATES[-1]].groupby('symbol'):
        records=json.loads((cache/(s+'.fund')).read_bytes())
        periods=[int(t.timestamp()*1000) for t in g.entry]
        for r in records:
            t=int(r['fundingTime'])
            utc=round(t/3600000)*3600000
            if r['symbol']!=s or abs(utc-t)>=60000:
                raise ValueError('bad funding timestamp')
            if any(a<utc<=a+7*D for a in periods):
                rows.append([s,t,utc,r['fundingRate'],r['markPrice']])
    out=pd.DataFrame(rows,columns=['symbol','time','utc','rate','mark'])
    if out.duplicated(['symbol','utc']).any():raise ValueError('duplicate')
    out.to_csv(ROOT/'funding.csv',index=False)
    print(len(out))

if __name__=='__main__':normalize(Path(sys.argv[1]))
