"""V12.146/147. Independent costed replays of the 240-minute reversal rule.

Inputs are verified public bars and a verified settlement calendar. Times UTC ms.
Outputs use signed funding cash flow (positive credits) and percentage drawdown.
"""
from math import isfinite, log
from statistics import median, pstdev

BAR = 900000
HOLD = 16 * BAR
FEE = .0007
CAPITAL = 1000.
FIXED = {'0.5': .005, '1': .01, '1.5': .015, '2': .02}


def adaptive(bars, i):
    """Two one-hour sigmas from 96 returns before the four tested candles."""
    if i < 101:
        raise ValueError('insufficient adaptive lookback')
    sigma = pstdev(log(bars[j]['close']/bars[j-1]['close']) for j in range(i-100,i-4))
    return max(.005, min(.02, 4*sigma))


def number(x):
    return type(x) in (float,int) and isfinite(x)


def bounds(bars, rates, start, end):
    if (not bars or type(start)!=int or type(end)!=int or start%BAR or end%BAR
            or not 0 < start < end):
        raise ValueError('invalid replay interval')
    first = bars[0]['time']
    if (type(first)!=int or first%BAR or start-first<101*BAR or
            first+len(bars)*BAR<end):
        raise ValueError('insufficient coverage')
    begin, stop = (start-first)//BAR, (end-first)//BAR
    for i in range(begin-101,stop):
        b=bars[i]
        if (type(b['time'])!=int or b['time']!=first+i*BAR
                or not all(number(b[k]) for k in ('open','high','low','close','volume'))
                or not (0 < b['low'] <= min(b['open'],b['close'])
                        <= max(b['open'],b['close']) <= b['high'] and b['volume']>0)):
            raise ValueError('invalid 15-minute candle')
    # The caller verifies settlement coverage (including confirmed zero rates).
    if any(type(t)!=int or t%(4*BAR) or not number(v) or abs(v)>=1
           for t,v in rates.items()):
        raise ValueError('invalid settlement')
    return begin, stop


def mark(pos, price):
    gross = pos['qty']*(price-pos['entry'])
    fees = FEE*pos['qty']*(pos['entry']+price)
    return gross+pos['funding']-fees, fees


def simulate(bars, rates, begin, stop, signals, limit):
    pos = None
    peak = CAPITAL
    realized = paid = funding = drawdown = 0.
    trades = []
    for i in range(begin,stop):
        b = bars[i]
        t, price = b['time'], b['open']
        if pos:
            # Funding immediately before a coincident exit, never on a new entry.
            change = -pos['qty']*price*rates.get(t,0.)
            pos['funding'] += change
            funding += change
            if t==pos['at']+HOLD:
                profit, fee = mark(pos,price)
                realized += profit
                paid += fee
                trades.append(dict(**pos, exit_time=t, exit_price=price, net=profit,
                                   fees=fee, stress=profit-fee))
                pos = None
        if not pos and i in signals and CAPITAL+realized>0:
            pos = dict(at=t, entry=price, qty=min(CAPITAL,CAPITAL+realized)/price,
                       threshold_pct=100*signals[i], funding=0.)
        unrealized, reserved = mark(pos,b['close']) if pos else (0.,0.)
        net, fees = realized+unrealized, paid+reserved
        equity = CAPITAL+net
        if not all(isfinite(x) for x in (equity,fees,funding,net-fees)):
            raise ValueError('nonfinite account')
        peak=max(peak,equity)
        drawdown=max(drawdown,100*(1-equity/peak))
    return dict(net=net, stress=net-fees, fees=fees, funding=funding,
                closed=len(trades), open=int(pos is not None), dd=drawdown,
                realized=realized, signals=len(signals),
                entries=len(trades)+int(pos is not None),
                wins=sum(t['net']>0 for t in trades),
                last_threshold_pct=100*limit, recent=trades[-5:], position=pos)


def replay(bars, rates, start, end):
    """One 1,000 USDT simulation per threshold on [start,end), no orders."""
    begin, stop = bounds(bars,rates,start,end)
    signals = {k:{} for k in (*FIXED,'adaptive')}
    for i in range(begin,stop):
        b = bars[i-1]
        if (b['close'] >= b['open'] or b['close'] > .995*b['high']
                or b['volume'] < 1.5*median(x['volume'] for x in bars[i-97:i-1])):
            continue
        for key,cut in dict(FIXED,adaptive=adaptive(bars,i)).items():
            if b['high'] >= (1+cut)*bars[i-4]['open']:
                signals[key][i]=cut
    limits = dict(FIXED,adaptive=adaptive(bars,stop-1))
    return {key:simulate(bars,rates,begin,stop,hits,limits[key]) for key,hits in signals.items()}
