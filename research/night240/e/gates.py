"""Rebuild M19.210 gate windows from existing caches. No downloader."""
import sys
import csv
from pathlib import Path
import study210 as s
import volatility210
import cascade225
import carry220
from history import guard
from weeks import summarize
from study205 import WINDOWS
from portfolio120 import write


def supplements(root):
    out = {}
    for symbol in ('BTC','ETH'):
        guard()
        data = cascade225.p.candles(root,symbol)
        spot = carry220.panel205.build(root,symbol)[1]
        _,futures,rates = carry220.perp(root,symbol)
        for period,start,end in WINDOWS:
            if period not in s.GATE:
                continue
            for bp in (7,14):
                proxy = cascade225.simulate(data,start,end,bp)[1]
                carry = carry220.replay(spot,futures,rates,start,end,bp,True)
                group = out.setdefault((period,bp),{})
                for k,rows,field in [('proxy',proxy,'pnl'),('carry',carry,'net')]:
                    group[symbol+k] = [(r['exit_ms'],r[field]/2) for r in rows]
    return out


def run(root):
    guard()
    extras = supplements(root)
    with (s.HERE/'scores210.csv').open() as f:
        ref = {(x['venue'],x['period'],int(x['bp']),x['base'],x['variant']):x for x in csv.DictReader(f)}
    features = volatility210.build(root)
    slow,fast = s.study195.phases185.build(root)
    rows = []
    for key,algo,changes,_,sat,_,_ in s.study195.runs(root,slow,fast):
        v,p,bp = key['venue'],key['period'],key['bp']
        if p not in s.GATE:
            continue
        def account(k,limit=False,half=False):
            book = s.account(algo,[] if k=='algo' else sat,changes,bp,k,features,limit,half)
            if not half:
                prior = ref[v,p,bp,k,'atr' if limit else 'original']
                stats = summarize(book,())
                for field,name in [('net','total'),('ex5','own'),('closed_dd','dd_pct')]:
                    if stats[name] is None and not prior[field]:
                        continue
                    if abs(stats[name]-float(prior[field]))>1e-6:
                        raise ValueError((key,k,field))
            return book
        original = {k:account(k) for k in ('algo','183')}
        for k in original:
            half = account(k,half=True)
            refs = dict(algo=original['algo'],rotation=original['183'],own=original[k],atr=account(k,True))
            for name,add in extras[p,bp].items():
                rows.append(dict(**key,base=k,extra=name,**s.score(sorted(half+add),refs)))
    totals = []
    for k in ('algo','183'):
        for name in sorted(extras['2022-23',7]):
            cases = [x for x in rows if x['base']==k and x['extra']==name]
            if len({(x['venue'],x['period'],x['bp']) for x in cases})!=len(cases) or len(cases)!=14:
                raise ValueError('incomplete')
            passed = {j:sum(x['pass_'+j] for x in cases) for j in refs}
            totals.append(dict(base=k,extra=name,n=len(cases),**passed,accepted=min(passed.values())==14))
    write('windows235.csv',rows)
    write('gates235.csv',totals)


if __name__=='__main__':
    run(Path(sys.argv[1]))
