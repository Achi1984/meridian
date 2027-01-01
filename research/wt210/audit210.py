"""External offline references on PYTHONPATH. See README for pinned sources."""
from check210 import *
from year_ref import exclude
from itertools import product

def years_check():
    for gate in (True,False):
        rows=list(select(source(),gate))
        ref=exclude([(int(day(r)[:4]),r['r'],r['z']) for r in rows])
        assert set(ref)==set(range(2022,2027))
        for yr,(end,double,dd) in ref.items():
            kept=[r for r in rows if day(r)[:4]!=str(yr)]
            assert abs(value(kept)-end)<1e-10 and abs(value(kept,2)-double)<1e-10
            assert round(100*dd,4)==summary('x',kept)[6]
    print('10 year exclusions verified')

def verify():
    from contact_ref import contact as reference
    data=load()
    for r in select(source()):
        x=data[r['t']]
        evidence=x['evidence']
        pts=[(ts,p) for k,ts,p in evidence]
        i,why,j=reference(r['p'],r['d'],pts)
        assert (evidence[i][0],why,evidence[j][0])==(x['i'],x['status'],x['j'])
    n=0
    for d in (1,-1):
        for prices in product([97.5,98.5,100,101.5,102.5],repeat=5):
            pts=list(zip([0,1,999,1000,1001],prices))
            assert contact(100,d,pts)==reference(100,d,pts), (d,pts)
            n+=1
    print(len(data),'historical sequences',n,'boundary cases')

if __name__=='__main__':
    years_check()
    verify()
