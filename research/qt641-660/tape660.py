from data660 import pd,orders,files
from decimal import Decimal as D, ROUND_FLOOR
import zipfile

def take(a,target,quote):
    qty=value=0.
    for p,q in a[['price','qty']].itertuples(index=False,name=None):
        n=min(q,(target-value)/p if quote else target-qty)
        qty+=n
        value+=n*p
        if (value if quote else qty)>=target-1e-9:
            break
    return qty,value

def run(d=None,archives=None,symbol='DOT'):
    if d is None:
        archives=files()
        d=orders()
    samples={}
    slots=set(d.start)|set(d.start+pd.Timedelta('120min'))
    for day in sorted({t.date() for t in slots}):
        f=archives[f'{symbol}USDT-aggTrades-{day}.zip']
        with zipfile.ZipFile(f) as z:
            with z.open(z.namelist()[0]) as raw:
                header=None if raw.read(1).isdigit() else 0
        a=pd.read_csv(f,usecols=[0,1,2,5,6],header=header)
        a.columns=['id','price','qty','ms','sell']
        if not a.ms.is_monotonic_increasing or a.id.duplicated().any() or a.sell.dtype!='bool':
            raise ValueError(day)
        a=a.set_index('ms')
        for t in slots:
            if t.date()==day:
                ms=t.value//10**6
                samples[t]=a.loc[ms+1000:ms+59999].copy()
    out=[]
    for r in d.itertuples():
        fast=r.vol>=5
        a=samples[r.start]
        if fast:
            q,v=take(a[~a.sell],1000,True)
        else:
            p=float((D(str(r.opening))*D('.9998')).quantize(D('.001' if symbol=='DOT' else '.00001'),rounding=ROUND_FLOOR))
            z=a[a.sell&(a.price<p)]
            v=min(1000.,(z.price*z.qty).sum())
            q=v/p
            if abs(v-1000*r.share)>1e-5:
                raise ValueError('passive drift')
        b=samples[r.start+pd.Timedelta('120min')]
        filled,revenue=take(b[b.sell],q,False) if q else (0.,0.)
        ok=abs(filled-q)<1e-7 and abs(v-1000*r.share)<1e-5
        gross=revenue-v-r.full_paid*q
        fees=(v*(7 if fast else 2)+7*revenue)/10000
        out.append(dict(start=r.start,fast=fast,planned=1000*r.share,entry=v,qty=q,exit_qty=filled,
            covered=ok,base=r.base,replay=gross-fees if ok else None,stress=gross-2*fees if ok else None))
    return pd.DataFrame(out)

if __name__=='__main__':
    run().to_csv('fills.csv',index=False,float_format='%.12g')
