"""PF11–30. Isolated nominal slot test. All times Unix seconds, UTC."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import groupby
from math import fsum, isfinite, sqrt
from pathlib import Path
import csv
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'guide50'))
from pf50 import LANES, TEST, WINDOWS, simulate, sources

END = WINDOWS[1][1]
START = 1000.


def calendar(ts):
    d = datetime.fromtimestamp(ts, timezone.utc).date()
    return d, d.isocalendar()[:2]


class Capital:
    def __init__(self):
        self.nav = self.peak = START
        self.dd = 0.
        self.days, self.weeks = Counter(), Counter()
        self.bad_days, self.bad_weeks = set(), set()
        self.daily, self.weekly = {}, {}

    def book(self, t, pnl):
        d, w = calendar(t)
        self.daily.setdefault(d, self.nav)
        self.weekly.setdefault(w, self.nav)
        self.days[d] += pnl
        self.weeks[w] += pnl
        self.nav += pnl
        self.peak = max(self.nav, self.peak)
        self.dd = max(self.dd, 1-self.nav/self.peak)

        if self.days[d] <= -.02*self.daily[d]:
            self.bad_days.add(d)
        if self.weeks[w] <= -.05*self.weekly[w]:
            self.bad_weeks.add(w)

    def halted(self, t):
        d, w = calendar(t)
        return self.dd >= .10-1e-12 or d in self.bad_days or w in self.bad_weeks


class History:
    """All already settled shadow legs contribute, regardless of occupancy."""
    def __init__(self, rows):
        self.pending = iter(sorted(rows, key=lambda x:x[1]))
        self.next = next(self.pending, None)
        self.sq, self.n = Counter(), Counter()

    def before(self, t):
        while self.next is not None and self.next[1]<t:
            _,_,_,coin,x = self.next
            for key in ('*',coin):
                self.n[key] += 1
                self.sq[key] += (x/3)**2
            self.next = next(self.pending, None)

    def inverse(self, coin):
        key = coin if self.n[coin]>=10 and self.sq[coin]>0 else '*'
        return sqrt(self.n[key]/self.sq[key]) if self.sq[key]>0 else 1.


def weights(rows, locked, history, risk):
    groups = defaultdict(list)
    for row in rows:
        groups[row[2]].append(row)
    used = set(locked)
    allocation = []
    for lane,legs in sorted(groups.items()):
        coins = {x[3] for x in legs}
        if len(coins)!=len(legs) or (lane=='qt' and len(legs)!=3):
            raise ValueError('duplicate or incomplete lane')
        if lane=='qt' and coins & used:
            continue
        for row in sorted(legs,key=lambda x:x[3]):
            if row[3] not in used:
                allocation.append(row)
                used.add(row[3])
    sizes = Counter(row[2] for row in allocation)
    raw = [(history.inverse(row[3]) if risk else 1.)/sizes[row[2]] for row in allocation]
    return [(row,w/fsum(raw)) for row,w in zip(allocation,raw)]


def replay(legs, slots, risk, protect, trace=None):
    if slots not in (1,3):
        raise ValueError('slots')
    size = 30./slots
    rows = []
    for row in legs:
        t,end,lane,coin,x = row
        if lane not in LANES or end<=t or not isfinite(x) or x < -1:
            raise ValueError('invalid leg')
        if any(start<=t<cut for start,cut in WINDOWS):
            rows.append(row)
    history = History(rows)
    cap = Capital()
    active, settlements = [], []
    counts = Counter()
    committed = lost = 0.
    by_coin = Counter()

    def settle(through):
        nonlocal active
        closed = sorted((b for b in active if b[0]<=through),key=lambda b:b[0])
        for end,g in groupby(closed,key=lambda b:b[0]):
            group = list(g)
            cap.book(end,fsum(b[1] for b in group))
            settlements.extend(b[1] for b in group)
        active = [b for b in active if b[0]>through]

    entries = sorted((r for r in rows if r[0]>=TEST),key=lambda r:r[0])
    for t,batch in groupby(entries,key=lambda r:r[0]):
        settle(t-1)
        history.before(t)
        batch = list(batch)
        counts['signals']+=1
        locked = set().union(*(b[2] for b in active))
        if sum(len(b[2]) for b in active)!=len(locked):
            raise ValueError('duplicate exposure')
        chosen = weights(batch,locked,history,risk)
        if protect and cap.halted(t):
            reason = 'halt'
        elif len(active)>=slots:
            reason = 'full'
        elif not chosen:
            reason = 'collision'
        else:
            reason = 'entered'
        counts[reason] += 1
        if reason!='entered':
            # Diagnostic only, impossible simultaneous standalone trades.
            independent = weights(batch,set(),history,risk)
            if all(row[1]<=END for row,w in independent):
                lost += size*fsum(row[4]*w/3 for row,w in independent)
                counts['valued']+=1
            continue
        counts['removed_legs'] += len(batch)-len(chosen)
        end = max(row[1] for row,w in chosen)
        coins = {row[3] for row,w in chosen}
        pnl = size*fsum(row[4]*w/3 for row,w in chosen) if end<=END else None
        active.append((end,pnl,coins))
        counts['max_slots'] = max(counts['max_slots'], len(active))
        committed += size*(min(end,END)-t)
        for row,w in chosen:
            by_coin[row[3]] += size*w
        if trace is not None:
            trace.append((t,[(r[2],r[3],w) for r,w in chosen]))
    settle(END)
    util = committed/(30*(END-TEST))
    return dict(slots=slots, inverse=int(risk), guard=int(protect),
                **{k:counts[k] for k in ('signals','entered','full','collision','halt',
                                          'removed_legs','max_slots','valued')},
                open=len(active), nav=cap.nav, dd=100*cap.dd,
                usage=100*util, free_nominal=30*(1-util), skipped_sum=lost,
                largest_share=100*max(by_coin.values(),default=0)/(sum(by_coin.values()) or 1),
                largest_coin=max(by_coin,key=by_coin.get,default=''),
                without_best=cap.nav-max(settlements,default=0),
                without_three=cap.nav-fsum(sorted(settlements)[-3:]))


def main():
    report = []
    for bp in (11,22):
        legs = list(sources(bp))
        print('PF01-10',bp,simulate(legs)['fixed'])
        for slots in (1,3):
            for risk in (False,True):
                for guard in (False,True):
                    report.append(dict(bp=bp,**replay(legs,slots,risk,guard)))
    with open('pf110.csv','w',newline='') as out:
        writer = csv.DictWriter(out,fieldnames=report[0],lineterminator='\n')
        writer.writeheader()
        for row in report:
            writer.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})


if __name__=='__main__':
    main()
