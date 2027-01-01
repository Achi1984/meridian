"""Frozen protocol #3889. Only completed observations enter the score."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'ttf210'))
from backtest import market,decide,ages,concentration,replay
from selection import lists,rank,price,COINS,MON,DAYS,e,FIXED
from study import START
from collections import Counter
import math,re,csv,json,hashlib
from statistics import mean


def score(a,b):
    if len(a)!=3 or len(b)!=3 or not all(0<x<math.inf for x in (*a,*b)):
        raise ValueError('price')
    prev = a[1]/a[0]-b[1]/b[0]
    now = a[2]/a[1]-b[2]/b[1]
    return (now-prev,prev) if a[2]>a[1] and now>0 and now>prev else None


def choose(history,fixed=False):
    maps = [{x['id']:x for x in rows} for rows in history]
    counts = [Counter(x['symbol'] for x in rows) for rows in history]
    btc = [price(m[1]) for m in maps]
    choices = []
    for r in history[-1][1:]:
        k,s = r['id'],r['symbol']
        if fixed and k not in FIXED:
            continue
        if not re.fullmatch('[A-Z0-9]+',s) or any('stablecoin' in tag or 'wrapped' in tag for tag in r.get('tags') or []):
            continue
        if any(k not in m or m[k]['symbol']!=s or c[s]!=1 for m,c in zip(maps,counts)):
            continue
        result = score([price(m[k]) for m in maps],btc)
        if result:
            choices.append((result[0],-r['cmcRank'],s,k,price(r),result[1]))
    return len(choices),max(choices,default=None)


def setup():
    Path('cmc').mkdir(exist_ok=True)
    d = e.panel()
    inputs = e.prepare(d)
    a = lists()
    choices = {}
    leaders = []
    for j,t in enumerate(MON):
        old = rank(a[j+8],a[j])
        leaders.append(old[1][3] if old[1] else None)
        if inputs[2][t]=='bull':
            choices[t,'old'] = old
            for key in ('five','new'):
                choices[t,key] = choose(a[j+6:j+9],key=='five')
    print(Counter(x[1][2] for (t,key),x in choices.items() if key=='new' and x[1]),flush=True)
    return d,inputs,choices,leaders,market(choices)


if __name__=='__main__':
    setup()
