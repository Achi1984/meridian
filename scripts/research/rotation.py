"""Reproduce the fixed plan with Python 3, no network or order API."""
import csv
from datetime import date
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent
WINDOWS = [('2020-01-01','2023-01-01'),('2023-01-01','2025-01-01'),('2025-01-01','2026-12-18')]


def read(symbol):
    with (ROOT / (symbol+'.csv')).open() as f:
        rows = [(date.fromisoformat(d),float(o),float(c)) for d,o,c in csv.reader(f)]
    assert all(0 < min(o,c) <= max(o,c) < float('inf') for _,o,c in rows)
    assert all((b[0]-a[0]).days == 1 for a,b in zip(rows,rows[1:]))
    return tuple(zip(*rows))


dates, bo, bc = read('BTC')
ed, eo, ec = read('ETH')
assert dates == ed


def target(rule, i):
    assert i >= 200
    series = [bc,ec]
    trend = [x[i-1] > mean(x[i-200:i]) for x in series]
    if rule == 'R90':
        momentum = [x[i-1]/x[i-91]-1 for x in series]
        k = int(momentum[1] > momentum[0])
        return (k,) if trend[k] and momentum[k] > 0 else ()
    assert rule == 'B50'
    return (0,1) if all(trend) and all(x[i-1]>x[i-51] for x in series) else ()


def run(rule, start, end, mult):
    a,b = [dates.index(date.fromisoformat(d)) for d in (start,end)]
    cash = peak = 10000.
    dd = turnover = 0.
    positions = {}
    trades = []
    cost = .0015 * mult
    for i in range(a,b+1):
        prices = (bo[i],eo[i])
        if i == b:
            want = ()
        elif rule == 'Hold':
            want = (0,1)
        elif dates[i].weekday() == 0:
            want = target(rule,i)
        else:
            want = tuple(positions)
        if tuple(positions) != want:
            for k,(units,basis) in positions.items():
                sales = units*prices[k]
                turnover += sales
                cash += sales*(1-cost)
                trades.append(sales*(1-cost)-basis)
            positions = {}
            if want:
                basis = cash/len(want)
                for k in want:
                    turnover += basis/(1+cost)
                    positions[k] = (basis/(1+cost)/prices[k],basis)
                cash = 0.
        equity = cash+sum(q*prices[k] for k,(q,_) in positions.items())
        peak = max(peak,equity)
        dd = min(dd,equity/peak-1)
    assert abs(sum(trades)+10000-cash)<1e-6
    losses = -sum(min(x,0) for x in trades)
    return [rule,start,end,mult,round(cash/100-100,3),round(dd*100,3),len(trades),
            round(sum(x>0 for x in trades)*100/len(trades),2) if trades else None,
            round(sum(max(x,0) for x in trades)/losses,3) if losses else None,
            round(turnover*.001*mult,2),round(turnover*.0005*mult,2)]


if __name__ == '__main__':
    with (ROOT/'results.csv').open('w',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('rule start exit mult netPct ddPct trades winPct PF feeUSDT slipUSDT'.split())
        for start,end in WINDOWS:
            for rule in ['Hold','R90','B50']:
                for mult in [1,2]:
                    w.writerow(run(rule,start,end,mult))
