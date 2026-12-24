"""M14.36 #2426. Historical attribution only, no execution decisions.

Run python causes.py ../m1435 ../raw15. M14.35 recorded no clipped trades
at 7 bp on the two portfolios. Contributions are fixed realized differences
attributed to entry times. Sensitivities remove PnL, not simulated activity.
Input PnL is rounded to five decimals. BTC regimes are descriptive subgroups,
not a replay of a regime-specific veto. All times UTC.
"""
from collections import defaultdict
from datetime import datetime, timezone
from math import fsum, isfinite
from pathlib import Path
import csv
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m1415'))
from study import BAR, COINS, MONTHS, load


def trend(bars,i):
    if i<97 or i>=len(bars):
        raise ValueError('lookback')
    return 'down' if bars[i-1][3]<bars[i-97][3] else 'other'


def effect(base,veto,conflict,net):
    if not isfinite(net) or conflict != (veto=='conflict'):
        raise ValueError('ledger')
    if base=='filled' and veto!='filled':
        return ('direct' if conflict else 'indirect'),-net
    if base!='filled' and veto=='filled':
        return 'replacement',net
    return 'unchanged',0.


def read(ledger,root):
    bars={m:load(root,'BTC',m)[:2] for m in MONTHS}
    data=[]
    with (ledger/'accounts.csv').open() as f:
        accounts={r['strategy']:r for r in csv.DictReader(f) if r['bps']=='7'}
    for year in (2025,2026):
        with (ledger/f'{year}.csv').open() as f:
            for x in csv.DictReader(f):
                t=int(x['entry'])*1000
                dt=datetime.fromtimestamp(t/1000,timezone.utc)
                if dt.year!=year or t%BAR or x['coin'] not in COINS or x['conflict'] not in ('0','1'):
                    raise ValueError('scope')
                first,b=bars[dt.strftime('%Y-%m')]
                flag=x['conflict']=='1'
                net=float(x['net_1000'])
                kind,value=effect(x['base'],x['veto'],flag,net)
                data.append(dict(year=year,month=dt.month,week=dt.strftime('%G-%V'),
                                 coin=x['coin'],entry=t//1000,trend=trend(b,(t-first)//BAR),
                                 conflict=flag,kind=kind,value=value,
                                 base=net if x['base']=='filled' else 0.,
                                 veto=net if x['veto']=='filled' else 0.))
        for k in ('base','veto'):
            a=accounts[k]
            if int(a['clipped']) or abs(fsum(x[k] for x in data if x['year']==year)-float(a['pnl'+str(year)]))>.01:
                raise ValueError('annual mismatch')
    if len({(x['coin'],x['entry']) for x in data})!=len(data) or len(data)!=871 or sum(x['conflict'] for x in data)!=272:
        raise ValueError('coverage')
    return data


def aggregate(rows,key):
    result=defaultdict(list)
    for x in rows:
        result[x[key]].append(x['value'])
    return result


def profile(period,axis,group,rows):
    result=dict(period=period,axis=axis,group=group,n=len(rows),
                conflicts=sum(x['conflict'] for x in rows))
    for k in ('base','veto','value'):
        result[k]=round(fsum(x[k] for x in rows),2)
    for k in ('direct','replacement','indirect'):
        v=[x['value'] for x in rows if x['kind']==k]
        result[k+'_n']=len(v)
        result[k]=round(fsum(v),2)
    return result


def sensitivity(period,rows,key):
    parts=aggregate(rows,key)
    winner=max(sorted(parts),key=lambda group:abs(fsum(parts[group])))
    amount=fsum(parts[winner])
    total=fsum(x['value'] for x in rows)
    return dict(period=period,axis=key,largest_abs=winner,amount=round(amount,2),
                delta=round(total,2),without=round(total-amount,2))


def decompose(a,b,key):
    """Jan-Nov 2026 minus Jan-Nov 2025, direct veto credits only.
    Symmetric split sum(n*mean): change in count by group times mean
    of the two periods' means, plus change in mean times mean count.
    A group observed once contributes solely to unmatched.
    These alternative decompositions must not be added across axes.
    """
    left,right=aggregate(a,key),aggregate(b,key)
    count=within=unmatched=0.
    for k in sorted(left.keys()|right.keys()):
        u,v=left[k],right[k]
        if not u or not v:
            unmatched+=fsum(v)-fsum(u)
            continue
        mu,mv=fsum(u)/len(u),fsum(v)/len(v)
        count+=(len(v)-len(u))*(mu+mv)/2
        within+=(mv-mu)*(len(v)+len(u))/2
    delta=fsum(x['value'] for x in b)-fsum(x['value'] for x in a)
    if abs(count+within+unmatched-delta)>1e-6:
        raise ValueError('decomposition')
    return dict(axis=key,count_effect=round(count,2),within_effect=round(within,2),
                unmatched=round(unmatched,2),delta=round(delta,2))


def write(name,data):
    with open(name+'.csv','w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
        out.writeheader()
        out.writerows(data)


def report(data):
    for x in data:
        x['id']=f"{x['coin']}-{x['entry']}"
    groups=[]
    checks=[]
    early=[x for x in data if x['year']==2025]
    paired=[x for x in early if x['month']<=11]
    late=[x for x in data if x['year']==2026]
    for period,rows in [('2025',early),('2025_Jan_Nov',paired),('2026_Jan_Nov',late),('all',data)]:
        groups.append(profile(period,'total','all',rows))
        for key in ('trend','coin','month'):
            for value in sorted({x[key] for x in rows}):
                groups.append(profile(period,key,value,[x for x in rows if x[key]==value]))
        checks.extend(sensitivity(period,rows,k) for k in ('id','week','month','coin'))
    write('causes',groups)
    write('concentration',checks)
    a,b=([x for x in rows if x['kind']=='direct'] for rows in (paired,late))
    write('mix',[decompose(a,b,k) for k in ('coin','month','trend')])


if __name__=='__main__':
    report(read(Path(sys.argv[1]),Path(sys.argv[2])))
