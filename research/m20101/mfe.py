"""M20.111–113: maximum observed net liquidation value before final sale."""
from collections import defaultdict
from math import fsum, isclose
from pathlib import Path
from statistics import median
import sys
import risk51
from engine import save, day
from trades81 import read, rounded


def inspect_path(prices, rates, entry, pieces, bp):
    """pieces = [(exit timestamp, entry notional, expected net), ...]."""
    ends = [row[0] for row in pieces]
    if not ends or len(set(ends)) != len(ends):
        raise ValueError('missing or duplicate sales')
    last = max(ends)
    missing = set()
    streams = []
    for end, size, realized in pieces:
        stream = {t: net for t, net, _, _ in
                  risk51.mark(prices, rates, entry, end, size, bp, missing)}
        if not isclose(stream[end], realized, rel_tol=0, abs_tol=1e-6):
            raise ValueError('exit mismatch')
        streams.append((end, stream))
    marks = {}
    for t in range((entry//risk51.Q+1)*risk51.Q, last, risk51.Q):
        if t not in missing:
            marks[t] = fsum(stream[min(t,end)] for end,stream in streams)
    peak_at = max(marks, key=marks.get) if marks else None
    peak = marks.get(peak_at)
    total_size = fsum(x[1] for x in pieces)
    return dict(last_exit=last, sales=len(pieces), size=total_size,
                net=fsum(x[2] for x in pieces), valid_marks=len(marks),
                missing=len(missing), peak_at=peak_at, peak_net=peak,
                peak_pct=None if peak is None else peak/total_size*100,
                positive=None if peak is None else peak>0,
                one_pct=None if peak is None else peak>=.01*total_size)


def positions(root, journal):
    groups = defaultdict(list)
    for r in read(journal):
        key = (r['era'], int(r['bp']), r['sleeve'], r['symbol'], int(r['entry']))
        groups[key].append((int(r['exit']), float(r['size']), float(r['pnl'])))
    for (era,bp,leg,coin,t), pieces in sorted(groups.items()):
        p, rates = risk51.path(root,era,coin,t,max(x[0] for x in pieces))
        yield dict(era=era,bp=bp,leg=leg,symbol=coin,entry=t,year=day(t).year,
                   **inspect_path(p,rates,t,pieces,bp))


def summary(rows):
    groups = defaultdict(list)
    for r in rows:
        for period in (r['era'], str(r['year']), 'both'):
            for leg in ('rotation', r['leg']):
                groups[r['bp'], period, leg].append(r)
    for (bp,period,leg), group in sorted(groups.items()):
        losses = [r for r in group if r['net']<0]
        observed = [r for r in losses if r['valid_marks']]
        positive = sum(r['positive'] for r in observed)
        one = [r for r in observed if r['one_pct']]
        yield dict(bp=bp,period=period,leg=leg,entries=len(group),
                   losses=len(losses),observed_losses=len(observed),
                   positive=positive,one_pct=len(one),
                   positive_share_pct=100*positive/len(observed) if observed else None,
                   one_share_pct=100*len(one)/len(observed) if observed else None,
                   median_peak_pct=median(r['peak_pct'] for r in observed) if observed else None,
                   loss_net=fsum(r['net'] for r in losses),
                   loss_net_after_one_pct=fsum(r['net'] for r in one),
                   missing_marks=sum(r['missing'] for r in group),
                   incomplete_losses=sum(bool(r['missing']) for r in losses))


if __name__=='__main__':
    root, journal, out = map(Path,sys.argv[1:])
    data = list(positions(root,journal))
    save(out/'mfedetail.csv',data)
    save(out/'mfe.csv',rounded(summary(data)))
