"""M20.21–30, offline only. Times UTC. All returns are decimal fractions."""
import csv
import hashlib
import math
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

END = date(2026, 11, 30)
CAPITAL = (1000, 10000)
MR = ('MR07','MR08','MR09','MR10')
PAIR = ('183','algo')
HASH = {
    ('early', 7): '4ba0cda7ba069245d73c180247b3b1172af1d71454431e9ce6a378e76da75138',
    ('early', 14): 'c1dc4e08b69367e88576992eded84dc2795787d611ee65dbcc83597221d4246d',
    ('OKX', 7): 'd2f81f0c5c3561630a676a8709c2b92ad8260e2224baf04749c08d28c5badfbf',
    ('OKX', 14): '043e47723ec287661c5b88c34461d8c38aa351db7e13777de5b66881acf3bfca',
}


def cycle(d):
    if date(2022,1,29) <= d <= date(2023,12,31):
        return 'early'
    if date(2024,1,29) <= d <= END:
        return 'OKX'
    raise ValueError('outside historical windows')


def stress(values):
    return sum(values) - sum(sorted((x for x in values if x > 0), reverse=True)[:5])


def replay(folder, era, bp, capital):
    """Fixed allocation, realized half-book PnL from #2783. 10k linear sensitivity only."""
    if capital not in CAPITAL or (era, bp) not in HASH:
        raise ValueError('unknown scenario')
    raw = (Path(folder)/f'flows_{era}_{bp}_215.csv').read_bytes()
    if hashlib.sha256(raw.replace(b'\r\n',b'\n').rstrip()+b'\n').hexdigest() != HASH[era,bp]:
        raise ValueError('unexpected input')
    trades, weeks, exits = [], defaultdict(float), defaultdict(float)
    for row in csv.DictReader(raw.decode().splitlines()):
        t = int(row['exit_ms'])
        d = datetime.fromtimestamp(t/1000, timezone.utc).date()
        if cycle(d) != era:
            raise ValueError('cycle')
        if row['base'] in ('algo_half','183_half'):
            net = float(row['pnl']) * capital / 1000
            trades.append(net)
            weeks[d.isocalendar()[:2]] += net
            exits[t] += net
    equity = peak = capital
    dd = 0.
    for t in sorted(exits):
        equity += exits[t]
        peak = max(peak,equity)
        dd = max(dd, 1-equity/peak)
    return dict(n=len(trades), net=equity-capital, realized_dd=dd,
                ex5rows=stress(trades), ex5weeks=stress(weeks.values()))


def allocations(closed_before=None):
    """Counts must be closed before the first simulation day. No selection by return."""
    choices = {'pair': {'183':.5,'algo':.5},
               'reserve': {'gold':.5,'cash':.5},
               'btc_hold': {'btc':1.}}
    for core in ('RE134','RE146'):
        choices[core] = {core:1.}
        choices[core+'_60'] = {core:.6,'183':.2,'algo':.2}
    if closed_before and all(closed_before.get(k,0) >= 100 for k in MR):
        choices['pair_mr'] = {k:1/6 for k in PAIR+MR}
    return choices


def convert(r, currency, prior_fx=None, fx=None):
    """Convert USD to USDT using USDT per USD marks. Require both endpoints."""
    if not math.isfinite(r) or r <= -1:
        raise ValueError('return')
    if currency == 'USDT':
        return r
    if currency != 'USD' or not all(x and math.isfinite(x) and x>0 for x in (prior_fx,fx)):
        raise ValueError('missing or invalid FX')
    result = (1+r)*fx/prior_fx-1
    if not math.isfinite(result) or result <= -1:
        raise ValueError('FX result')
    return result


def target(weights, history, cap):
    """Keep 50% of each highly correlated sleeve, remainder idle. Use prior marks only."""
    if not cap or len(weights) < 2:
        return weights.copy()
    if len(history)<63:
        return {}
    out = weights.copy()
    for a in weights:
        for b in weights:
            if a >= b:
                continue
            try:
                rho = statistics.correlation([r[a] for r in history[-63:]],
                                             [r[b] for r in history[-63:]])
            except statistics.StatisticsError:
                return {}  # No variance, no risk estimate.
            if rho >= .8:
                out[a],out[b] = weights[a]/2,weights[b]/2
    return out


def simulate(days, capital, bp, model, monthly=True, cap=False, closed_before=None, fx=None):
    """(date, net native mark returns) on contiguous UTC days. Monthly or buy-and-hold.
    RE, gold and cash in USD require daily FX. Returns include internal costs and funding. Charge external movement
    separately. Monthly weights use only prior days. Ending wealth includes unwind.
    """
    if capital not in CAPITAL or bp not in (7,14):
        raise ValueError('scenario')
    if cap and not monthly:
        raise ValueError('cap evaluated only on monthly rebalance')
    weights = allocations(closed_before)[model]
    book = {k:0. for k in weights}
    cash, peak, dd, fees, prev, hist = capital, capital, 0., 0., None, []
    rate = bp/10000
    for d, marks in days:
        era = cycle(d)
        if prev and (d-prev != timedelta(days=1) or cycle(prev) != era):
            raise ValueError('calendar')
        if prev is None or (monthly and prev.month != d.month):
            w = target(weights,hist,cap)
            # Solve V' = V - fee * sum(abs(target*V' - current)).
            gross = cash + sum(book.values())
            post = gross
            for _ in range(12):
                post = gross-rate*sum(abs(w.get(k,0)*post-v) for k,v in book.items())
            fees += gross-post
            book = {k:w.get(k,0)*post for k in weights}
            cash = post-sum(book.values())
        row = {}
        for k in weights:
            if k in ('RE134', 'RE146', 'cash', 'gold'):
                if fx is None:
                    raise ValueError('missing FX')
                row[k] = convert(marks[k], 'USD', fx.get(d-timedelta(days=1)), fx.get(d))
            else:
                row[k] = convert(marks[k], 'USDT')
        book = {k:v*(1+row[k]) for k,v in book.items()}
        hist.append(row)
        prev = d
        nav = cash + sum(book.values())*(1-rate)
        peak = max(peak,nav)
        dd = max(dd, 1-nav/peak)
    if not hist:
        raise ValueError('no observations')
    return dict(net=nav-capital, dd=dd, transfer_fees=fees+rate*sum(book.values()))


if __name__ == '__main__':
    import sys
    for period, cost in HASH:
        for amount in CAPITAL:
            print(period, cost, amount, replay(sys.argv[1],period,cost,amount))
