"""M14.21/22. All rotation inputs are observed before entry. #2417."""
from pathlib import Path
from datetime import datetime,timedelta
from collections import defaultdict
from statistics import median
import csv,sys
from pair import load as pair_load
from check1425.reference import pnl
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m1415'))
from study import scan,load,COINS,MONTHS,BAR

RULES=('L4','S4','Long','Short','S_common')


def dominance(d,series):
    cutoff=d-timedelta(days=2)
    last=cutoff-timedelta(days=(cutoff.weekday()+1)%7)
    a,b=series.get(last),series.get(last-timedelta(days=7))
    return (a,a-b) if a and b else (None,None)


def result(b,r,i,n,side,bp):
    qty=1000/b[i][0]
    cost=qty*(b[i][0]+b[i+n][0])*bp/10000
    paid=qty*sum(r.get(j,0)*b[j][0] for j in range(i+1,i+n+1))
    net=side*(qty*(b[i+n][0]-b[i][0])-paid)-cost
    reference=pnl(side,b[i][0],b[i+n][0],paid,bp/10000)
    if abs(net-reference)>1e-7:
        raise ValueError('independent reference mismatch')
    return net


def events(root,extra):
    with open('caps.csv') as f:
        caps={datetime.strptime(d,'%Y%m%d').date():100*int(b)/int(total)
              for d,b,total in csv.reader(f) if b and total}
    eth,_=pair_load('ETH',root,extra)
    groups=defaultdict(list)
    for x in scan(root):
        if x['accept']:
            groups[x['entry'][:7]].append(x)
    for m in MONTHS:
        tables={c:load(root,c,m) for c in COINS+['BTC']}
        for x in groups[m]:
            dt=datetime.fromisoformat(x['entry'])
            t=int(dt.timestamp())*1000
            start,b,r=tables[x['coin']]
            i=(t-start)//BAR
            def change(c):
                z=tables[c][1]
                return z[i-1][3]/z[i-97][3]
            btc=change('BTC')
            strength=eth[t-BAR][1]/eth[t-97*BAR][1]/btc-1
            count=sum(change(c)>btc for c in COINS)
            dom,delta=dominance(dt.date(),caps)
            off=None if delta is None else int(sum((delta<0,strength>0,count>=8))>=2)
            long=32 if x['longer'] else 16
            short=32 if b[i+15][3]<min(b[i][0],b[i+11][3]) else 16
            row=dict(coin=x['coin'],t=t//1000,off=off,year=x['year'],week=x['week'],
                     dom=dom,delta=delta,eth=100*strength,rotation=count)
            for k,n,side in zip(RULES,[16,16,long,short,long],[1,-1,1,-1,-1]):
                for bp in (7,14):
                    row[k+str(bp)]=result(b,r,i,n,side,bp)
            if abs(row['Long7']-x['filtered_dynamic'])>1e-6:
                raise ValueError('base mismatch')
            yield row


def write(name,data):
    with open(name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def report(data):
    if len(data)!=871 or round(sum(x['Long7'] for x in data),2)!=1959.21:
        raise ValueError('unexpected sample')
    write('events',[{k:x[k] for k in ('coin','t','off')} for x in data])
    weeks=defaultdict(float)
    for x in data:
        weeks[x['week']]+=x['Long7']
    top=sorted(weeks,key=weeks.get,reverse=True)[:5]
    profile=[]
    comparisons=[]
    for group,fn in [('top5',lambda x:x['week'] in top),
                     ('loss',lambda x:weeks[x['week']]<0),
                     ('rest',lambda x:x['week'] not in top and weeks[x['week']]>=0),
                     ('offensive',lambda x:x['off']==1),('defensive',lambda x:x['off']==0),
                     ('2025',lambda x:x['year']=='2025'),('2026',lambda x:x['year']=='2026'),
                     ('all',lambda x:True)]:
        subset=[x for x in data if fn(x)]
        known=[x for x in subset if x['off'] is not None]
        stats={k:round(median(x[k] for x in known),4) if known else None
               for k in ('dom','delta','eth','rotation')}
        profile.append(dict(group=group,n=len(subset),covered=len(known),
                            offensive=sum(x['off'] for x in known),**stats))
        for k in RULES:
            v=[x[k+'7'] for x in subset]
            totals=defaultdict(float)
            for x in subset:
                totals[x['week']]+=x[k+'7']
            comparisons.append(dict(group=group,rule=k,n=len(v),net=round(sum(v),2),
                wins=sum(z>0 for z in v),loss30=sum(z<=-30 for z in v),
                stress=round(sum(x[k+'14'] for x in subset),2),
                ex5=round(sum(sorted(totals.values())[:-5]),2) if len(totals)>5 else None))
    write('rotation',profile)
    write('sides',comparisons)


if __name__=='__main__':
    report(list(events(Path(sys.argv[1]),Path(sys.argv[2]))))
