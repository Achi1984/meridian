"""M20.56–60. Monthly targets are never treated as daily returns."""
import csv
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from math import isfinite
import sys
if not (__name__ == "__main__" and sys.argv[1:] == ["--re134"]):
    import portfolio

WINDOWS = {'early': (date(2022,1,29), date(2023,12,31)),
           'OKX': (date(2024,1,29), date(2026,11,30))}
TARGETS = {'2898':'b0303f24bab7468c6a6355bb999e9ab471cc2c5bb33daabe620296c113e4f697',
           '2916':'b57fdeade4cc1416b162935cb47db75cb26eef5d1ff9a68322cadb1dfd9efbe9'}
DAY = timedelta(days=1)


def targets(directory):
    copies = []
    for pr, digest in TARGETS.items():
        raw = Path(directory,pr+'.csv').read_bytes().replace(b'\r\n',b'\n').rstrip()+b'\n'
        if sha256(raw).hexdigest() != digest:
            raise ValueError('target source changed')
        book = {}
        for r in csv.DictReader(raw.decode().splitlines()):
            d = date.fromisoformat(r['first_open'])
            x = Decimal(r['RE134'])
            if d > portfolio.END or d in book or x not in (Decimal('.25'),Decimal('.5'),Decimal('.75')):
                raise ValueError('target')
            book[d] = x
        copies.append(book)
    if copies[0] != copies[1] or len(copies[0]) != 143:
        raise ValueError('RE134 copies disagree')
    return copies[0]


def prior(book, d):
    portfolio.cycle(d)
    prior_d = max(t for t in book if t < d)
    if d-prior_d > timedelta(days=35):
        raise ValueError('stale target')
    return book[prior_d]


def diagnostic(directory, flows):
    book = targets(directory)
    for (era,bp) in portfolio.HASH:
        ref = portfolio.replay(flows,era,bp,1000)
        grouped = defaultdict(list)
        with Path(flows,f'flows_{era}_{bp}_215.csv').open() as f:
            for r in csv.DictReader(f):
                if r['base'] in ('algo_half','183_half'):
                    d = datetime.fromtimestamp(int(r['exit_ms'])/1000,timezone.utc).date()
                    grouped[prior(book,d)].append(Decimal(r['pnl']))
        if (sum(map(len,grouped.values())) != ref['n']
                or abs(float(sum(sum(x) for x in grouped.values()))-ref['net'])>1e-7):
            raise ValueError('unreconciled')
        for q, values in sorted(grouped.items()):
            yield era,bp,str(q.normalize()),len(values),sum(values)


def compare(era, bp, returns, fx):
    """Daily net sleeve returns by date, FX expressed in USDT per USD.
    Require all three marks each day. No resampling, no return proxy.
    Weekly stress uses changes in liquidation NAV, including final exit costs.
    """
    start,end = WINDOWS[era]
    if bp not in (7,14) or not fx or not returns:
        raise ValueError('missing or invalid inputs')
    n = (end-start).days+1
    dates = [start+DAY*i for i in range(n)]
    if set(dates) != set(returns) or set(fx) != set(dates)|{start-DAY}:
        raise ValueError('nonidentical calendars')
    if not all(type(v) in (float,int) and isfinite(v) and v>0 for v in fx.values()):
        raise ValueError('FX')
    days = []
    for d in dates:
        row = returns[d]
        for k in ('RE134','183','algo'):
            x = row.get(k)
            if type(x) not in (float,int) or not isfinite(x) or x <= -1:
                raise ValueError('missing or invalid daily return')
        days.append((d,row))
    results = {}
    for model in ('RE134_60','pair','RE134'):
        for monthly in (False,True):
            last,weekly = 1000,[]
            for i,d in enumerate(dates,1):
                if d.weekday() == 6 or d==end:
                    stats = portfolio.simulate(days[:i],1000,bp,model,monthly,fx=fx)
                    nav = 1000+stats['net']
                    weekly.append(nav-last)
                    last = nav
            results[model,monthly] = dict(stats,ex5weeks=portfolio.stress(weekly))
    return results


def re134_only():
    """Run from original cached research/re131140. No FX, no portfolio combination."""
    sys.path.insert(0,str(Path.cwd()))
    import engine as e
    if e.old.r.END != '2026-11-30':
        raise ValueError('cutoff')
    c,o,rate,btc,b,_ = e.old.prev.inputs()
    if any(x.index.max().date()>WINDOWS["OKX"][1] for x in (c,btc)):
        raise ValueError('locked')
    for era,(start,end) in {'control':(date(2020,1,1),WINDOWS["OKX"][1]),**WINDOWS}.items():
        dates = c.loc[start.isoformat():end.isoformat()].index
        data = e.old.inputs(c,o,rate,btc,b,dates)
        for cost in ('base','stress'):
            eq,last,fees,*_ = e.simulate(data,'RE134',cost,1)
            net,_,dd,_,_,ex5 = e.p.metric(eq)
            if era=='control' and abs(net-{'base':883.5678056,'stress':823.1655777}[cost])>1e-6:
                raise ValueError('unreconciled #2898')
            yield era,cost,dates[0].date(),dates[-1].date(),len(eq),*(f'{x:.7f}' for x in (net,fees,dd,ex5))


if __name__ == '__main__':
    writer = csv.writer(sys.stdout,lineterminator='\n')
    if sys.argv[1:] == ['--re134']:
        writer.writerow(['era','cost','first','last','sessions','net_USD','fees_USD','DD_pct','ex5weeks_USD'])
        writer.writerows(re134_only())
    else:
        writer.writerow(['era','side_bp','prior_RE134_ETF_target','half_book_exits','crypto_net_USDT'])
        writer.writerows(diagnostic(sys.argv[1],sys.argv[2]))
