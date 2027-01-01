"""Diagnose liquidation coverage and align reported events by both clocks."""
import pandas as pd
import csv,gzip
from direct import collect_days

def peak(seconds):
    x=sorted(set(seconds))
    j=best=0
    for i,t in enumerate(x):
        while t-x[j]>=60:
            j+=1
        best=max(best,i-j+1)
    return best

def window(rows,t):
    return [event//1000000 for event,seen,side in rows
            if t-900000000<=event<t and t-900000000<=seen<t and side=='buy']

def run(ref=None):
    files=collect_days()
    a=pd.read_csv('events.csv',parse_dates=['start']).query('cost==1')
    data={}
    diag=[]
    for (s,d),h in files.items():
        if h=='missing':
            continue
        with gzip.open('direct/'+s+'-'+d+'.gz','rt') as f:
            rows=[(int(r['timestamp']),int(r['local_timestamp']),r['side']) for r in csv.DictReader(f)]
        data[s,d]=rows
        start=pd.Timestamp(d).value//1000
        for i in range(1,97):
            end=start+i*900000000
            v=window(rows,end)
            k=peak(v)
            if ref and ref(v)!=k:
                raise ValueError('reference mismatch')
            diag.append(dict(symbol=s,day=d,bucket=i,peak=k))
    checks=[]
    for r in a.itertuples():
        t=r.start-pd.Timedelta('1min')
        day=(t-pd.Timedelta('15min')).strftime('%Y-%m-%d')
        rows=data.get((r.symbol,day))
        if rows is not None:
            v=window(rows,t.value//1000)
            checks.append(dict(symbol=r.symbol,start=r.start,buy_peak=peak(v),maker=r.maker))
    if not ref:
        d=pd.DataFrame(diag)
        d['cluster']=d.peak>=3
        d.groupby('symbol').agg(days=('day','nunique'),windows=('peak','size'),clusters=('cluster','sum')).to_csv('coverage.csv')
        pd.DataFrame(checks,columns=['symbol','start','buy_peak','maker']).to_csv('matched.csv',index=False)

if __name__=='__main__':
    run()
