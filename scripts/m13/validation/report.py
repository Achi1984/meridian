from skeptic import *

def interval(x):
    starts=np.random.default_rng(1326).integers(262,size=(10000,66))
    idx=((starts[:,:,None]+np.arange(4))%262).reshape(10000,-1)[:,:262]
    return np.quantile(np.array(x)[idx].sum(axis=1),[.025,.975])

def run(ref=None):
    check()
    out=[]
    def record(name,block,bp,rows,factor=1.):
        x=weeks(rows)
        m=metrics(x)
        if ref:
            alt=ref([dict(day=r['day'],net=float(r['net'])) for r in rows])
            for k,v in m.items():
                assert math.isclose(alt[k],v,abs_tol=1e-6),(k,v,alt)
        if block!='full': m['t']=''
        lo,hi=interval(x) if block=='full' else ('','')
        out.append(dict(series=name,block=block,bp=bp,n=len(rows),**m,lo=lo,hi=hi,
                        exposure_factor=factor,normalized=m['net']*factor,normalized_ex5=m['ex5']*factor))
    for block in ('full','early','late'):
        for bp in (10,20):
            rows=read(ROOT/f'{block}{bp}.csv')
            record('joint',block,bp,rows)
            amount=[float(r['planned']) for r in rows]
            factor=sum(amount)/sum(min(2.5,v) for v in amount)
            record('cap',block,bp,scaled(rows),factor)
    for name in ['base','M','MP']:
        record(name,'full',10,read(ROOT.parent/f'regime/ledger_{name}.csv'))
    with (ROOT/'results.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=out[0],lineterminator='\n')
        w.writeheader()
        for row in out: w.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})
if __name__=='__main__':
    import sys
    if len(sys.argv)>1:
        sys.path.insert(0,sys.argv[1])
        from reference import verify
        run(verify)
    else: run()
