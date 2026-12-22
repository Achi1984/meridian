"""Fixed historical experiment #2263. No trading interface or network access."""
import hashlib
import json
import math
from pathlib import Path
import sys
import zipfile

DIGEST = '8349dd5a85b6064ebb87089501107ba6db44c118e0cd22f3f7ae1e56fdbaeef0'
START = 1000.


def policy(bars):
    """Non-overlapping confirmation pairs. Close t changes the target at open t+2."""
    goals = [1.] * len(bars)
    prior = 0
    weight = 1.
    for t in range(199, len(bars)-2):
        sma = math.fsum(b[2] for b in bars[t-199:t+1]) / 200
        close = bars[t][2]
        side = -1 if close < .98*sma else 1 if close > 1.02*sma else 0
        if side and side == prior:
            weight = min(1., max(.25, weight+.25*side))
            prior = 0
        else:
            prior = side
        goals[t+2] = weight
    return goals


def account(bars, goals, rate):
    if len(bars) != len(goals) or not bars:
        raise ValueError('invalid panel')
    cash = peak = START
    units = turnover = dd = 0.
    amounts, weights, events = [], [], []
    last = None
    for (date, op, close), target in zip(bars, goals):
        if not (0 <= target <= 1 and op > 0 and close > 0):
            raise ValueError('invalid price or weight')
        if last != target:
            # Cost is charged on the traded amount, not the entire account.
            holding = units*op
            gap = (cash+holding)*target-holding
            trade = gap/(1+rate*target if gap >= 0 else 1-rate*target)
            cash -= trade+abs(trade)*rate
            units += trade/op
            turnover += abs(trade)
            if cash < -1e-8 or units < -1e-8:
                raise ArithmeticError('negative balance')
            if last is not None:
                events.append([date,last,target])
            last = target
        amount = units*close
        amounts.append(amount)
        weights.append(amount/(cash+amount))
        nav = cash+amount*(1-rate)
        peak = max(peak,nav)
        dd = max(dd,100*(1-nav/peak))
    turnover += amount  # final NAV already includes this exit
    return dict(net=nav-START, dd=dd, avg_usd=math.fsum(amounts)/len(bars),
                avg_pct=100*math.fsum(weights)/len(bars), cost=turnover*rate,
                turnover=turnover, initial_pct=100*goals[0], changes=len(events),
                events=events)


def passive(bars, rate, goal, mode):
    """Ex-post attribution only. Fixed units from first open through liquidation."""
    op = bars[0][1]
    cap = START/(1+rate)
    prices = [b[2] for b in bars]
    if mode == 'usd':
        notional = goal*op/(math.fsum(prices)/len(prices))
        if notional > cap+1e-8:
            return None
        notional = min(cap, notional)
    elif mode == 'weight':
        lo, hi = 0., cap
        ratios = [p/op for p in prices]
        for _ in range(55):
            mid = (lo+hi)/2
            cash = START-mid*(1+rate)
            pct = 100*math.fsum(mid*r/(cash+mid*r) for r in ratios)/len(ratios)
            if pct < goal:
                lo = mid
            else:
                hi = mid
        notional = (lo+hi)/2
    else:
        raise ValueError(mode)
    initial = min(1., notional/(START-notional*rate))
    result = account(bars,[initial]*len(bars),rate)
    if abs(result['avg_usd' if mode=='usd' else 'avg_pct']-goal)>1e-7:
        raise ArithmeticError('unmatched exposure')
    return result


def run(data):
    rows = []
    for symbol in ('BTC-USD','ETH-USD','GLD','QQQ'):
        bars = data[symbol]
        bps = (10,5,10) if symbol.endswith('-USD') else (2,4,4)
        goals = policy(bars)
        for year in (2018,2022):
            if year == 2018 and symbol=='ETH-USD':
                continue
            ids = [i for i,b in enumerate(bars) if year <= int(b[0][:4]) < year+4]
            if ids[0] < 202:
                raise ValueError('missing warmup')
            period = [bars[i] for i in ids]
            for mult in (1,2):
                rate = sum(bps)*mult/10000
                active = account(period,[goals[i] for i in ids],rate)
                simulations = dict(hold=account(period,[1.]*len(ids),rate), ladder=active,
                                   usd=passive(period,rate,active['avg_usd'],'usd'),
                                   weight=passive(period,rate,active['avg_pct'],'weight'))
                for mode,result in simulations.items():
                    row = dict(symbol=symbol,year=year,mult=mult,mode=mode,days=len(ids))
                    if result is None:
                        row['unavailable'] = 'required opening purchase exceeds cash'
                    else:
                        row.update(result)
                        for key,bp in zip(('commission','spread','slippage'),bps):
                            row[key] = result['turnover']*bp*mult/10000
                    rows.append(row)
    return rows


if __name__ == '__main__':
    with zipfile.ZipFile(sys.argv[1]) as archive:
        raw = archive.read('inputs.json')
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError('input differs from #2261')
    results = run(json.loads(raw))
    Path('steps.json').write_text(json.dumps(results,allow_nan=False,indent=2)+'\n')
    import csv
    fields = ['symbol','year','mult','mode','days','initial_pct','avg_usd','avg_pct',
              'changes','net','dd','cost','commission','spread','slippage','turnover','unavailable']
    with open('comparison.csv','w',newline='') as output:
        writer = csv.DictWriter(output,fieldnames=fields,extrasaction='ignore',lineterminator='\n')
        writer.writeheader()
        for row in results:
            writer.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})
