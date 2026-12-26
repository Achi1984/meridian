"""Cross-check after the frozen warmup; different ATR seeds by design."""
import sys,math,unittest
from pathlib import Path
import ref210,study210

def check(symbol,bars,raw):
    other=ref210.atr(bars)
    first=(study210.study205.EARLY-1638316800000)//14400000-1
    for v,w in zip(raw[first:],other[first:],strict=True):
        if not math.isclose(v,w,rel_tol=1e-9,abs_tol=1e-12):
            raise ValueError((symbol,v,w))
    print(symbol,len(raw)-first,flush=True)

def budget(cap,weight,sigma,held,fee,limited):
    amount=original(cap,weight,sigma,held,fee,limited)
    if limited:
        used=math.fsum(a for _,a,_ in held.values())
        risk=math.fsum(a*v/2/(1+fee) for _,a,v in held.values())
        expected=ref210.budget(cap,weight,sigma/2,used,risk,fee)
        if abs(amount-expected)>1e-8:
            raise ValueError('risk drift')
    return amount

if __name__=='__main__':
    original=study210.core.budget
    study210.core.budget=budget
    try:
        study210.run(Path(sys.argv[1]),check)
    finally:
        study210.core.budget=original
