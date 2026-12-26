"""Reconcile unchanged Claude reference then normalize the exit fee in memory."""
from algo import *
def verify(root,out):
    guard()
    from scripts.m194_reference import reference as ref
    source=Path(ref.__file__).read_text()
    expr='2 * notional * bps / 10000'
    if source.count(expr)!=1: raise ValueError('reference changed')
    ns={}
    exec(compile(source.replace(expr,'(notional + qty * x["open"]) * bps / 10000'),ref.__file__,'exec'),ns)
    b,r,start=load(root)
    sp,pp=pressure(root)
    with (out/'trades.csv').open() as f:
        own=list(csv.DictReader(f))
    results=[]
    for label,a,z in [('full',start,END),('older',start,CUT),('repeat',CUT,END),('early_exFunding',START,start),('2021_exFunding',START,1640995200000)]:
        lo,hi=(a-START)//STEP,(z-START)//STEP
        convert=lambda v:[x if math.isfinite(x) else None for x in v[lo:hi]]
        args=(b[lo:hi],r if a>=start else {},convert(sp),convert(pp))
        for mode in ('long','short','both'):
            for c in (7,14):
                name=f'{label}_{mode}_{c}'
                ts=[x for x in own if x['run']==name]
                old=ref.simulate(*args,mode,c)
                new=ns['simulate'](*args,mode,c)
                for x,y,t in zip(old,new,ts,strict=True):
                    if x[:3]!=y[:3] or y[:3]!=tuple(int(t[k]) for k in ('entry','exit','side')) or abs(y[3]-float(t['net']))>1e-8:raise ValueError((name,t))
                results.append(dict(run=name,count=len(ts),flat=round(sum(x[-1] for x in old),8),normalized=round(sum(x[-1] for x in new),8)))
    save(out/'reference.csv',results)
    print(sum(x['count'] for x in results))
if __name__=='__main__':verify(*map(Path,sys.argv[1:]))
