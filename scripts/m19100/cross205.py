"""Cross-check indicators and signal decisions before producing portfolios."""
from pathlib import Path
import math,sys
import ref205,study205,controls205

def check(bars,events):
    ref=ref205.indicators([bars[t] for t in sorted(bars)])
    for (_,_,e,a,b,c),(ema,atr,entry,exit_) in zip(events,ref,strict=True):
        if (b,c)!=(entry,exit_) or not all(math.isclose(x,y,rel_tol=1e-12) for x,y in ((e,ema),(a,atr))):
            raise ValueError('signal mismatch')
    print(len(ref),flush=True)

if __name__=='__main__':
    root=Path(sys.argv[1])
    study205.combine(study205.spot(root,check),controls205.controls(root))
