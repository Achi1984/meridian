"""Extract pre-open RE134 targets, excluding all execution prices."""
from contextlib import chdir
from pathlib import Path
import sys
import pandas as pd
import core81


def schedule(dates,signals):
    prior=None
    for i,signal in sorted(signals.items()):
        q=max(.25,signal[0]-.25)
        reb=i==0 or dates[i-1].year!=dates[i].year or prior!=q
        yield dates[i],30*signal[2],q/3 if reb else 0.
        prior=q


def run(root,out):
    out=out.resolve()
    sys.dont_write_bytecode=True
    with chdir(root):
        core81.require()
        sys.path.insert(0,str(Path.cwd()))
        import engine as e
        c,_,_,btc,b,_=e.old.prev.inputs()
        if max(c.index.max(),btc.index.max())>pd.Timestamp(core81.END):
            raise ValueError('cutoff')
        rows=[]
        for era,(a,z) in e.s.ERAS.items():
            dates=c.loc[max(a,'2016-01-01'):z].index
            signals=e.old.signals(c,dates,btc,b)
            rows.extend([era,*r] for r in schedule(dates,signals))
        pd.DataFrame(rows,columns=['era','date','btc','etf']).to_csv(out/'orders.csv',index=False)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
