"""Reconcile signal-level results on the frozen WT120 opportunities."""
import csv,json,math,sys
from datetime import datetime,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wt60'))
from replay import summary
START=datetime(2021,12,30)


def select(rows,arms):
    free=0
    used=[]
    missing=0
    for row in rows:
        if row['j']<free:
            continue
        free=1+max(row[a][0] for a in arms)
        if any(row[a][1]=='missing' for a in arms):
            missing+=1
        else:
            used.append(row)
    return used,missing


def intervals(rows,arm):
    return [(x['j'],x[arm][0]) for x in rows if x[arm][1]!='miss']


def metrics(rows,arm):
    seq=[(x['j']//96,*x[arm][2:],0,0) for x in rows if x[arm][1]!='miss']
    slots=intervals(rows,arm)
    occupied=sum(b-a+1 for a,b in slots)
    return [len(rows),len(rows)-len(seq),*summary(seq)[:6],occupied,occupied/4,
            len({a//96 for a,b in slots})]


def yr(row):
    return (START+timedelta(minutes=15*row['j'])).year


def save(name,rows):
    with open(name,'w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(rows)


def run():
    data=json.loads(Path('ledger.json').read_text())
    algo=[x for x in data if x['s']=='ALGO']
    sol=[x for x in data if x['s']=='SOL']
    assert len(algo)==90 and len(sol)==701
    plans=[('ALGO',algo,[a]) for a in ('active','base','tape')]+[
        ('paired',algo,['active','tape']),('SOL',sol,['active'])]
    header='group arm missing attempts misses trades wins end dd_pct stress minus3 bars hours days'.split()
    out=[header]
    paths={}
    for group,rows,arms in plans:
        selected,missing=select(rows,arms)
        for arm in arms:
            out.append([group,arm,missing,*metrics(selected,arm)])
            paths[group+'_'+arm]=intervals(selected,arm)
        if group=='paired':
            for label,subset in [('filled',[x for x in selected if x['tape'][1]!='miss']),
                                 ('not_filled',[x for x in selected if x['tape'][1]=='miss'])]:
                out.append([label,'active',0,*metrics(subset,'active')])
        if group=='SOL':
            for side in (-1,0,1):
                subset=[x for x in selected if (x['btc']>0)-(x['btc']<0)==side]
                out.append(['btc'+str(side),'active',0,*metrics(subset,'active')])
            for year in range(2022,2027):
                for name,keep in [('year',True),('omit',False)]:
                    subset=[x for x in selected if (yr(x)==year)==keep]
                    out.append([name+str(year),'active',0,*metrics(subset,'active')])
    save('results.csv',out)
    Path('intervals.json').write_text(json.dumps(paths,separators=(',',':')))
    checks=[['entry_utc','direction','price','trades','bar_fill','zero_ms','delayed_ms','status']]
    for x in algo:
        checks.append([str(START+timedelta(minutes=x['j']*15)),x['d'],x['limit'],x['prints'],
                       x['base'][1]!='miss',x['zero'],x['hit'],x['tape'][1]])
    save('orders.csv',checks)
    print('zero disagrees',sum((r[5] is not None)!=r[4] for r in checks[1:]))
    print('delayed: lost/gained',sum(r[4] and r[6] is None for r in checks[1:]),
          sum(not r[4] and r[6] is not None for r in checks[1:]))


if __name__=='__main__':
    run()
