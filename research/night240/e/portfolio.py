"""M19.231–235. Portable using only scripts/m19100 and the nine cash-flow files."""
import csv
import sys
import math
import statistics
from datetime import datetime, timezone, timedelta
from pathlib import Path
from weeks import summarize, top5, weekly
from history import guard
from portfolio120 import write


def calendar(start,stop):
    t = datetime.fromisoformat(start)
    weeks = set()
    while t<datetime.fromisoformat(stop):
        weeks.add(t.isocalendar()[:2])
        t += timedelta(days=1)
    return sorted(weeks)


def compare(base,extra,full,dates):
    a,b = weekly(base),weekly(extra)
    if not a or not b or (a.keys()|b.keys())-set(dates):
        raise ValueError('incomplete or out of scope')
    combined = sorted(base+extra)
    mix = summarize(combined,top5(weekly(full)))
    addon = summarize(extra,())
    losses = {w for w in a if a[w]<0}
    def contribution(skip):
        return math.fsum(b.get(w,0.) for w in losses.difference(skip))
    try:
        corr = statistics.correlation([a.get(w,0.) for w in dates],[b.get(w,0.) for w in dates])
    except statistics.StatisticsError:
        corr = None
    return dict(correlation=corr,weeks=len(dates),shared=len(a.keys()&b.keys()),
                losses=len(losses),loss_net=math.fsum(a[w] for w in losses),
                helped=sum(b.get(w,0)>0 for w in losses),hurt=sum(b.get(w,0)<0 for w in losses),
                contribution=contribution([]),contribution_no5=contribution(top5(b)),
                half_base=math.fsum(a.values()),half_extra=addon['total'],
                net=mix['total'],dd_pct=mix['dd_pct'],no5=mix['own'],
                no5extra=addon['own'],no5fullbase=mix['common'],
                no5halfbase=summarize(combined,top5(a))['common'],
                joint_top5='|'.join(f'{y}-W{w:02d}' for y,w in mix['top']))


def run(root):
    def read(name):
        guard()
        with (root/name).open() as f:
            return list(csv.DictReader(f))
    out = []
    proxy = read('cascadetrades225.csv')
    for era in ('early','Binance','OKX'):
        period,start,end = (('2022-23','2022-01-29','2024-01-01') if era=='early'
                            else ('2024-26','2024-01-29','2026-12-01'))
        dates = calendar(start,end)
        for bp in ('7','14'):
            source = read(f'flows_{era}_{bp}_215.csv')
            def account(k):
                return [(int(r['exit_ms']),float(r['pnl'])) for r in source if r['base']==k]
            for symbol in ('BTC','ETH'):
                carry = read(f'flows_{symbol}_220.csv')
                addons = {'carry':[(int(r['exit_ms']),float(r['net'])/2) for r in carry
                                   if r['era']==period and r['bp']==bp],
                          'proxy':[(int(r['exit_ms']),float(r['pnl'])/2) for r in proxy
                                   if r['period']==period and r['bp']==bp and r['symbol']==symbol]}
                for k in ('algo','183'):
                    for name,rows in addons.items():
                        out.append(dict(era=era,bp=bp,base=k,extra=symbol+name,
                            **compare(account(k+'_half'),rows,account(k),dates)))
    write('portfolio235.csv',out)


if __name__=='__main__':
    run(Path(sys.argv[1]))
