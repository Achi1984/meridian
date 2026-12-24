"""Reconstruct frozen M14.30 events. Outcomes used only for settlement."""
import json,sys
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1430'))
from replay30 import triggers,combine,Replay,write,COINS,MONTHS,BAR,scan,rows,load
from portfolio import changes,veto


def months(root):
    longs=defaultdict(list)
    for x in scan(root):
        if x['accept']:
            longs[x['entry'][:7]].append(x)
    for m in MONTHS:
        b,r={},{}
        short=defaultdict(set)
        entries=defaultdict(dict)
        for c in COINS:
            start,b[c],r[c]=load(root,c,m)
            quote=[float(line[7]) for line in rows(root,c,m,'15m')]
            for j in triggers(b[c],quote):
                short[j].add(c)
        for x in longs[m]:
            c=x['coin']
            t=int(datetime.fromisoformat(x['entry']).timestamp())
            i=(1000*t-start)//BAR
            n=32 if x['longer'] else 16
            change=changes(b[c],i)
            blocks=[k for k in COINS if k==c or veto(change,changes(b[k],i))]
            funding=[[t+900*(j-i),1000*b[c][j][0]/b[c][i][0]*r[c][j]]
                     for j in range(i+1,i+n+1) if j in r[c]]
            entries[i][c]=dict(id=f'{t}-{c}',coin=c,t=t,end=t+n*900,conflict=c in short[i],
                net=x['filtered_dynamic'],stress=x['stress_filtered_dynamic'],blocks=blocks,funding=funding)
        yield start,b,r,entries,short


def cache(data):
    data.sort(key=lambda x:(x['t'],x['coin']))
    if len(data)!=871 or sum(x['conflict'] for x in data)!=272 or len({x['id'] for x in data})!=871:
        raise ValueError('event coverage')
    Path('cache.json').write_text(json.dumps(data,allow_nan=False))


if __name__=='__main__':
    cache([x for _,_,_,entries,_ in months(Path(sys.argv[1])) for row in entries.values() for x in row.values()])
