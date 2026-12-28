"""Offline cross-check of one common V2-V5 paper export, never a liveness claim."""
from decimal import Decimal as D
from pathlib import Path
import json,sys
LEVELS=dict(V2=None,V3=D('.50'),V4=D('.30'),V5=D('.75'))
def require(x):
    if not x:raise ValueError('inconsistent or incomplete snapshot')
def unique(pairs):
    require(len(pairs)==len(dict(pairs)))
    return dict(pairs)
def load(p):
    def reject(s):raise ValueError(s)
    return json.loads(Path(p).read_bytes(),object_pairs_hook=unique,parse_float=D,parse_constant=reject)
def check(start,cp,s):
    require(start==dict(mode='paper',after=1797800166,initial=1000,levels=LEVELS))
    b=cp['base']
    require(s['mode']=='paper' and s['start']==b['start']==1797800167 and
            s['asof']==b['asof'] and s['start']<=s['asof']<=s['reported']<1798761600)
    require(set(s['accounts'])==set(LEVELS) and cp['missing']==s['missing']>=0)
    result={}
    for k,level in LEVELS.items():
        a=s['accounts'][k]
        x=b['depth_test'] if k=='V2' else cp[k]
        require(a['threshold']==level and a['arm']==k and a['initial']==1000 and not x['halted'])
        require(a['metrics']==cp['stats'][k] and a['start']==s['start'] and a['asof']==s['asof'])
        require(a['cash']==x['cash'] and a['spread']==x['spread'] and a['slippage']==x['slip'])
        require(a['trades']==x['trades']>=a['wins']==x['wins']>=0)
        p=x['pos']
        for field in ('symbol','side','qty'):
            require(a[field]==(p[field] if p else (0 if field=='qty' else None)))
        for key,v in [('net',x['mark']-1000 if x['mark'] is not None else None),('realized',x['cash']-1000),('fees',x['fees'])]:
            require(v is not None and abs(a[key]-v)<=D('0.00000051'))
        result[k]={key:a[key] for key in ('net','realized','fees','spread','slippage','trades','qty')}
    return dict(accounts=result,asof=s['asof'],missing=s['missing'],live_verified=False)
if __name__=='__main__':
    folder=Path(sys.argv[1])
    print(json.dumps(check(*(load(folder/name) for name in ['start.json','checkpoint.json','status.json'])),default=str))
