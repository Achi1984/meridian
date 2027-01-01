"""BTC impulse and alt reaction. No text, funding or exchange-account access."""
import csv,json,math,sys
from datetime import datetime,timezone
from statistics import mean
from collections import Counter,defaultdict
from pathlib import Path


def delayed(side,b0,b1,a0,a1):
    if side not in (-1,1) or not all(math.isfinite(x) and x>0 for x in (b0,b1,a0,a1)):
        raise ValueError('invalid price')
    return 0<=side*(a1/a0-1)<side*(b1/b0-1)


def ret(p,side,cost):
    x=p[3]/p[2]
    return (side*(x-1)*10000-cost*(1+x))


def select(row):
    t,b,oi0,oi1,*assets = row
    if isinstance(b,dict):
        if not b['backup']:
            return 'unknown_noncluster'
        side=b['backup']
        is_cluster=1
    else:
        (_,up,usd),(_,down,usd2)=b
        if usd==usd2:
            return 'neutral'
        side=1 if usd>usd2 else -1
        is_cluster=int((up if side==1 else down)>=3)
    if oi0 is None or oi1 is None:
        return 'missing_oi'
    if not assets or len(assets[0])!=20 or any(
            x is None or not math.isfinite(x) or x<=0 for p in assets[0] for x in p):
        return 'missing_prices'
    btc,*alts=assets[0]
    lag=[p for p in alts if delayed(side,*btc[:2],*p[:2])]
    dt=datetime.fromtimestamp(t,timezone.utc)
    out=dict(ts=t,day=dt.date().isoformat(),side=side,cluster=is_cluster,backup=int(isinstance(b,dict)),
             fall=int(oi1<oi0),oidelta=100*(oi1/oi0-1),impulse=side*(btc[1]/btc[0]-1)*10000,
             follow=ret(btc,side,0),n=len(lag))
    for label,group in [('all',alts),('lag',lag)]:
        for d,c in [(1,0),(1,11),(1,22),(-1,11),(-1,22)]:
            k=label+('rev' if d<0 else '')+str(c)
            out[k]=mean(ret(p,d*side,c) for p in group) if group else None
    return out


def describe(rows):
    if not rows:
        return '0 | — | — | — | — | — | — | — | —'
    days=defaultdict(list)
    for r in rows:
        days[r['day']].append(r['lag11'])
    top=max(days,key=lambda d:sum(days[d]))
    values=[r['lag11'] for r in rows if r['day']!=top]
    v=[len(rows),len(days),*[round(mean(r[k] for r in rows),2)
       for k in ('lag0','lag11','lag22','lagrev11','lagrev22','all11')],
       round(mean(values),2) if values else '—']
    return ' | '.join(str(x) for x in v)


def process(paths):
    months,days,manifest={}, {}, {}
    for path in paths:
        for line in Path(path).read_text().splitlines():
            key,h,items=json.loads(line)
            if key in manifest:
                raise ValueError('duplicate')
            manifest[key]=h
            (days if len(key)==10 else months)[key]=items
    if len(months)!=36 or len(days)!=35:
        raise ValueError('coverage')
    with open('btc.csv','w') as f:
        print('ts,close',file=f)
        for k in sorted(months):
            for t,c in months[k]:
                print(t,c,sep=',',file=f)
    Path('hashes.json').write_text(json.dumps(manifest,sort_keys=True,indent=1)+'\n')
    counts=Counter()
    valid=[]
    for day,lines in sorted(days.items()):
        offset=int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())
        assert [x[0] for x in lines]==list(range(offset,offset+86400,3600))
        for row in lines:
            x=select(row)
            if isinstance(x,str):
                counts[x]+=1
            else:
                valid.append(x)
    with open('windows.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=valid[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(valid)
    print('LF01–10',counts,len(valid))
    for cluster in (1,0):
        for fall in (1,0):
            cell=[r for r in valid if r['cluster']==cluster and r['fall']==fall]
            print(cluster,fall,len(cell),len(set(r['day'] for r in cell)),*[round(mean(r[k] for r in cell),2)
                  for k in ('oidelta','impulse','follow','all11')] if cell else [])
    print('LF11–20')
    sample=[r for r in valid if r['n']]
    primary=[r for r in sample if r['cluster'] and r['fall']]
    for name,group in [('C+OI',primary),('C stable',[r for r in sample if r['cluster'] and not r['fall']]),
                       ('no C down',[r for r in sample if not r['cluster'] and r['fall']]),
                       ('no C stable',[r for r in sample if not r['cluster'] and not r['fall']]),
                       ('buy',[r for r in primary if r['side']==1]),('sell',[r for r in primary if r['side']==-1]),
                       *[(str(y),[r for r in primary if r['day'].startswith(str(y))]) for y in range(2024,2027)]]:
        print('|',name,'|',describe(group),'|')
    print(Counter(r['day'] for r in primary))
    print('lag11 winners',sum(r['lag11']>0 for r in primary),'legs',sum(r['n'] for r in primary))


if __name__=='__main__':
    process(sys.argv[1:])
