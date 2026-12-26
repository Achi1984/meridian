"""M19.143. Attribute protection at the original filled quantity only."""
from functools import lru_cache
import json
import math
from pathlib import Path

from history import guard, M
from switch130 import simulate


@lru_cache(maxsize=1)
def _rates(path,mtime):
    guard()
    rates = {int(t):v for t,v in json.loads(path.read_bytes())['rates'].items()}
    guard(max(rates,default=0))
    return rates


def parts(t,bars,rates,i,j,qty,bp):
    """Signed early minus late, with funding through each respective exit."""
    guard(t+j*M)
    if not (5<i<j<len(bars) and 0<qty<math.inf and bp in (7,14)):
        raise ValueError('trade bounds')
    def price(k):
        row = bars[k]
        if row['time']!=t+k*M or not 0<row['open']<math.inf:
            raise ValueError('invalid price')
        return row['open']
    x,y,z = price(5),price(i),price(j)
    def paid(k):
        return qty*math.fsum(price(n)*rates[t+n*M] for n in range(6,k+1)
                             if (t+n*M)%(480*M)==0)
    before,after = paid(i),paid(j)
    pnl = qty*(z-x)-qty*(x+z)*bp/10000-after
    price_effect = qty*(y-z)
    fees = qty*(z-y)*bp/10000
    funding = after-before
    delta = math.fsum((price_effect,fees,funding))
    return pnl,dict(price=price_effect,fees=fees,funding=funding,delta=delta)


def explain(root,left,phase,changes,bp,mode,period):
    guard()
    if mode not in ('adaptive','recovery'):
        raise ValueError('long-only mode required')
    root = Path(root)
    left = list(left)
    _,audit = simulate(left,[],phase,bp,mode)
    prices = {r[0]:r[4] for r in left}
    path = root/'m194/ALGO_bars.json'
    rates = _rates(path,path.stat().st_mtime_ns)
    out = []
    for tr in audit:
        entry,late = tr['entry'],tr['exit']
        key = (entry,'protect',bp)
        if key not in changes:
            continue
        early,ret = changes[key]
        guard(early)
        t = entry-5*M
        guard(t+720*M)
        if not (entry<early<late and early%M==late%M==t%M==0):
            raise ValueError('invalid timing')
        i,j = (early-t)//M,(late-t)//M
        k = i//60*60
        if k not in (60,120,180) or not 1<=i-k<=6:
            raise ValueError('invalid protection horizon')
        bars = json.loads((root/f'm195/paths/{t}.json').read_bytes())
        if bars[5]['open']!=prices[entry]:
            raise ValueError('entry price mismatch')
        qty = round(tr['notional']/prices[entry])
        if qty%10 or abs(qty*prices[entry]-tr['notional'])>1e-8:
            raise ValueError('invalid lot')
        base, effects = parts(t,bars,rates,i,j,qty,bp)
        for actual,expected in ((base,tr['pnl']),(base+effects['delta'],tr['notional']*ret)):
            if not math.isclose(actual,expected,rel_tol=0,abs_tol=1e-7):
                raise ValueError('attribution mismatch')
        out.append(dict(period=period,bp=bp,mode=mode,phase=tr['phase'],entry=entry,
                        early=early,late=late,qty=qty,k=k,extended=j>246,**effects))
    return out
