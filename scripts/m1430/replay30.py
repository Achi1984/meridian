"""Frozen offline test #2420. Market inputs through November 2026 only."""
import csv,sys
from collections import defaultdict
from datetime import datetime,timezone
from math import isfinite
from pathlib import Path
from statistics import median,correlation
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1425'))
from reserve import Replay
from rotation import result,write
from pair import load as load_pair
from study import scan,load,rows,COINS,MONTHS,BAR
from check1430.reference import failed

SINGLE=('base','eth','rotation','both','failed')
ALL=SINGLE+('combined','filtered_combined')


def triggers(b,q):
    if len(b)!=len(q) or not all(isfinite(x) and x>=0 for x in q):
        raise ValueError('bad volume')
    i=97
    while i+32<len(b):
        o,h,_,x,_=b[i-1]
        peak=max(z[1] for z in b[i-21:i-1])
        if h>peak and x<peak and x<o:
            ref=median(q[i-97:i-1])
            hit=ref>0 and q[i-1]>=2*ref
            if hit!=failed(o,h,x,peak,q[i-1],ref):
                raise ValueError('reference mismatch')
            if hit:
                yield i
                i+=32
                continue
        i+=1


def flags(bars,eth,i,t):
    def ratio(c):
        return bars[c][i-1][3]/bars[c][i-97][3]
    btc=ratio('BTC')
    return (eth[t-BAR][1]/eth[t-97*BAR][1]>btc,
            sum(ratio(c)>btc for c in COINS)>=8)


def combine(longs,shorts):
    return {c:c in longs for c in set(longs)^set(shorts)}


def summarize(events):
    output=[]
    for year in ('all','2025','2026'):
        for rule in SINGLE:
            group=[x for x in events if rule in x['rules'] and year in ('all',x['year'])]
            weeks=defaultdict(float)
            for x in group:
                weeks[x['week']]+=x['net']
            net=sum(weeks.values())
            output.append(dict(period=year,rule=rule,n=len(group),wins=sum(x['net']>0 for x in group),
                loss30=sum(x['net']<=-30 for x in group),net=round(net,2),
                mean=round(net/len(group),3) if group else None,
                stress=round(sum(x['stress'] for x in group),2),
                ex5=round(net-sum(sorted(weeks.values(),reverse=True)[:5]),2) if len(weeks)>5 else None))
    return output


def run(root,extra):
    eth,_=load_pair('ETH',root,extra)
    base=defaultdict(list)
    for x in scan(root):
        if x['accept']:
            base[x['entry'][:7]].append(x)
    accounts={(k,bp):Replay('switch',bp) for k in ALL for bp in (7,14)}
    events=[]
    conflicts=defaultdict(int)
    for m in MONTHS:
        b,r={},{}
        signals=defaultdict(lambda:{k:{} for k in SINGLE})
        for c in COINS+['BTC']:
            start,b[c],r[c]=load(root,c,m)
            if c!='BTC':
                q=[float(row[7]) for row in rows(root,c,m,'15m')]
                for i in triggers(b[c],q):
                    if any(r[c].get(j,0) is None for j in range(i+1,i+33)):
                        raise ValueError('ambiguous funding')
                    signals[i]['failed'][c]=False
                    n=32 if b[c][i+15][3]<min(b[c][i][0],b[c][i+11][3]) else 16
                    dt=datetime.fromtimestamp((start+i*BAR)/1000,timezone.utc)
                    events.append(dict(year=m[:4],week=dt.strftime('%G-%V'),rules=['failed'],
                        net=result(b[c],r[c],i,n,-1,7),stress=result(b[c],r[c],i,n,-1,14)))
        for x in base[m]:
            t=int(datetime.fromisoformat(x['entry']).timestamp()*1000)
            i=(t-start)//BAR
            e,a=flags(b,eth,i,t)
            rules=[k for k,on in zip(SINGLE[:4],(True,e,a,e and a)) if on]
            for k in rules:
                signals[i][k][x['coin']]=True
            events.append(dict(year=m[:4],week=x['week'],rules=rules,
                net=x['filtered_dynamic'],stress=x['stress_filtered_dynamic']))
        for i in range(97,len(b['BTC'])):
            s=signals.get(i)
            if s:
                for k,lk in [('combined','base'),('filtered_combined','both')]:
                    conflicts[k]+=len(s[lk].keys() & s['failed'].keys())
                    s[k]=combine(s[lk],s['failed'])
            for (k,bp),account in accounts.items():
                if s or account.open:
                    account.step(start,i,b,r,s[k] if s else {})
        if any(a.open for a in accounts.values()):
            raise ValueError('settlement')
    report=summarize(events)
    if report[0]['n']!=871 or report[0]['net']!=1959.21:
        raise ValueError('baseline')
    write('signals',report)
    output=[]
    with open(ROOT/'m1420/weeks.csv') as f:
        ref={row['week']:float(row['net']) for row in csv.DictReader(f)}
    for (k,bp),account in accounts.items():
        row=account.summary()
        row['strategy']=k
        row['conflicts']=conflicts[k]
        weak=[account.weeks.get(w,0) for w,p in ref.items() if p<0]
        row.update(weak_net=round(sum(weak),2),weak_positive=sum(v>0 for v in weak),
            corr=round(correlation(list(ref.values()),[account.weeks.get(w,0) for w in ref]),4))
        output.append(row)
    if output[0]['net']!=919.66:
        raise ValueError('portfolio baseline')
    write('accounts',output)
    with open('weekly_accounts.csv','w') as f:
        w=csv.writer(f)
        w.writerow(['week','ref',*ALL])
        for week,v in ref.items():
            w.writerow([week,v,*[round(accounts[k,7].weeks.get(week,0),4) for k in ALL]])


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
