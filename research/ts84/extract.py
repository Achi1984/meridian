"""Run only from the isolated #2898 research/re131140 checkout with original inputs."""
from pathlib import Path
import sys
import pandas as pd

if __name__ == '__main__':
    sys.path.insert(0,str(Path.cwd()))
    import engine
    c,o,r,_ = engine.p.load()
    names=['SPY','QQQ','GLD']
    data=c.loc['2015-01-01':'2026-11-30',names].copy()
    # These are the only openings used by the frozen annual controls.
    required=data.groupby(data.index.year).head(2).index
    data=data.join(o.loc[required,names].add_suffix('_open')).assign(rate=r)
    data.to_csv(sys.argv[1],lineterminator='\n')
