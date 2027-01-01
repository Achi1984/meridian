import os,sys
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path('../btc181-190').resolve()))
import transfer as tr
from sources import urls,collect

def run():
    extra=collect(k.replace('ALGO',sym) for sym in ['DOT','XRP'] for k in urls()
       if 'ALGO' in k and ('2026-' in k or '1m-2025-12' in k))
    here=Path.cwd()
    try:
        os.chdir('../btc181-190')
        files={k:v.resolve() for k,v in tr.get().items()}
    finally:
        os.chdir(here)
    files.update(extra)
    tr.TICK.update(DOT=.001,XRP=.0001)
    events=[]
    for sym in tr.TICK:
        for y in ([2024,2025,2026] if sym=='ALGO' else [2026]):
            events.extend(tr.year(files,y,sym))
    d=pd.DataFrame(events)
    d=d[d.state==1].copy()
    d.to_csv('events.csv',index=False,float_format='%.12g')
    lines=[]
    for (sym,y,cost),g in d.groupby(['symbol',d.start.dt.year,'cost']):
        lines.append(dict(symbol=sym,year=y,cost=cost,n=len(g),fills=g.limit.count(),
            maker=g.maker.sum(),taker=g.taker.sum(),ex3=g.maker.sum()-g.maker.nlargest(3).sum()))
    pd.DataFrame(lines).to_csv('summary.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
