"""Reproduce the two independent M20 sleeves before combining exit weeks."""
import csv
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import marks141
import phases185,short195,short136,risk51


def run(root,prev,out):
    base=Path(__file__).resolve().parents[1]/'m20121/short136.csv'
    with base.open() as f:
        ref={(r['era'],int(r['bp']),r['allocation']):r for r in csv.DictReader(f)}
    trades=pd.read_csv(out/'carrytrades220.csv')
    markets=dict(marks141.sources(root))
    results=[]
    slow,_=phases185.build(root)
    with (out/'flows.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['era','bp','book','exit','net'])
        for era in ('early','OKX'):
            signals,_=short195.signals(root,slow,era)
            for bp in (7,14):
                core=short136.defensive(root,prev,era,bp)
                hedge=short136.isolated(root,era,bp,signals)
                for name,w,h in [('defensive',1.,short136.Book()),('cash',.8,short136.Book()),('short',.8,hedge)]:
                    row=ref[era,bp,name]
                    np.testing.assert_allclose(short136.metrics(core,w,h),
                        [float(row[k]) for k in list(row)[3:]],atol=1e-6,rtol=0)
                results.extend(marks141.measure(era,bp,core,hedge,trades,markets))
                for label,b in [('core',core),('short',hedge)]:
                    for t,v in sorted(b.sales.items()):
                        writer.writerow([era,bp,label,t,v])
    pd.DataFrame(results).to_csv(out/'marked.csv',index=False,float_format='%.9f')
    print('12 previous M20 cases verified')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
