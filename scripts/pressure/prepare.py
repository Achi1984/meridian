"""Extract pre-entry covariates from archived inputs and Coin Metrics supply CSVs."""
from datetime import date,timedelta
from pathlib import Path
import csv,gzip,json,sys


def prepare(archive,rotation):
    with open('signals.csv') as f:
        rows=[r for r in csv.DictReader(f) if r['rank']!='0']
    wanted={(r['day'],r['coin']) for r in rows}
    oi={}
    for i in range(8):
        with gzip.open(archive/f'legs{i}.gz','rt') as f:
            for d,c,_,_,_,v in map(json.loads,f):
                if (d,c) in wanted:
                    oi[d,c]=v
    with rotation.open() as f:
        context={r['day']:r for r in csv.DictReader(f)}
    supply=[]
    for symbol in ('usdt','usdc'):
        with open(symbol+'.csv') as f:
            supply.append({d:float(v) for d,v in csv.reader(f) if v})
    with open('context.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('day coin oi_before oi_after dominance_delta stable_delta supply_delta'.split())
        for r in rows:
            d,c=r['day'],r['coin']
            a,b=[str(date.fromisoformat(d)-timedelta(days=j)) for j in (2,9)]
            def delta(k):
                return float(context[a][k])-float(context[b][k]) if context[a][k] and context[b][k] else ''
            check=sum(s[a]-s[b] for s in supply) if all(a in s and b in s for s in supply) else ''
            w.writerow([d,c,*oi[d,c],delta('share'),delta('stable'),check])


if __name__=='__main__':
    prepare(Path(sys.argv[1]),Path(sys.argv[2]))
