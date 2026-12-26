"""Portfolio contributions, unchanged paths. Reconcile against reported net."""
from study import *
def contributions(folder,output):
    guard()
    books={s:market(folder/(s+'.json')) for s in SYMS}
    with (output/'journal.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if '_portfolio_' in r['run']]
    result=[]
    for run in sorted(set(r['run'] for r in rows)):
        _,_,cost,cap,trail=run.split('_')
        for s in SYMS:
            ts=[r for r in rows if r['run']==run and r['symbol']==s]
            sizes=[float(x['qty'])*books[s].b[int(x['i'])]['open'] for x in ts]
            result.append(dict(bps=cost,cap=round(float(cap),6),trail=trail,symbol=s,n=len(ts),
                mean_size=round(sum(sizes)/len(ts),4),below_5=sum(q<5 for q in sizes),
                **{k:round(sum(float(t[k]) for t in ts),5) for k in ['gross','fees','funding','net']}))
    with (output/'outcomes.csv').open() as f:
        for x in csv.DictReader(f):
            if x['variant']!='portfolio': continue
            group=[r for r in result if all(str(r[k])==x[k] for k in ['bps','cap','trail'])]
            if len(group)!=3 or abs(sum(r['net'] for r in group)-float(x['net']))>.0001: raise ValueError('reconciliation')
    save(output/'contributions.csv',result)
if __name__=='__main__': contributions(*map(Path,sys.argv[1:]))
