"""Optional cross-check with Claude #2334. Supply archive directory as argument."""
import json,sys,math
from pathlib import Path
from types import SimpleNamespace
from replay import load
from scripts.audit2333.stop_audit import stop_fill,funding_cash

def check(src):
    rates={}
    for i in range(8):
        with (src/f'extra{i}.jsonl').open() as f:
            for c,d,_,_,_,v in map(json.loads,f): rates[c,d]=v
    a=load()
    for r in a.itertuples():
        if r.hit:
            for stress,actual in [(False,r.fill),(True,r.high)]:
                ref=stop_fill(1.1*r.x,r.o,r.n,r.h,stress)
                assert math.isclose(ref,actual,abs_tol=1e-10)
        values=rates[r.coin,r.day]
        marks={h*3600:SimpleNamespace(o=mark) for h,_,_,mark in values}
        settlements={h*3600:rate for h,_,rate,_ in values}
        for m,expected in [(7200,r.total),(r.m+1 if r.hit else 7200,r.earned)]:
            cash=funding_cash(100/r.x,marks,settlements,0,60*m)
            assert abs(cash-expected)<1e-8
    print(len(a),'funding pairs and',a.hit.sum(),'fill pairs matched')

if __name__=='__main__': check(Path(sys.argv[1]))
