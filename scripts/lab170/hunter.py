"""V12.166–167. Fixed candidate rules, no strategy selection or execution.

UTC millisecond open times. The caller verifies OHLCV and funding coverage.
A candidate at t uses bars closing at or before t and only funding settled
at least one full bar earlier. All fills are simulated elsewhere on OKX.
"""
from math import ceil, isfinite
from statistics import median

BAR = 900_000
DAY = 96*BAR
OKX = ('BTC', 'ETH', 'SOL')
COINS = dict(funding=OKX, flush=OKX, volume=OKX, relative=('ETH', 'SOL'), spread=('BTC',))
RULES = {
    'funding': '15 Minuten nach Funding gegen das Vorzeichen ab 1 bp und dem 90. Perzentil der Beträge der vorherigen 7 Tage.',
    'flush': 'Gegenbewegung nach mindestens 1,5 % in einer Stunde, doppeltem Volumen der letzten Schockkerze gegenüber dem 24-h-Median und einer Umkehrkerze (Liquidationsindikator ohne Liquidationsdaten).',
    'volume': 'Dem Schlussausbruch aus der vorigen 6-Stunden-Spanne bei mindestens doppeltem Volumen gegenüber dem 24-h-Median folgen.',
    'relative': 'ETH oder SOL beim Überschreiten von ±1,5 Prozentpunkten gegenüber BTC in 4 Stunden in Richtung der eigenen gleichgerichteten Bewegung handeln.',
    'spread': 'BTC auf OKX gegen die erste Abweichung des OKX/Binance-Preisverhältnisses um mindestens 5 bp vom rollierenden Median der vorigen 24 Stunden handeln (einseitig).'
}


def _history(bars, first, end):
    rows = [b for b in bars if first <= b['time'] < end]
    if len(rows)*BAR != end-first or any(b['time'] != first+i*BAR for i,b in enumerate(rows)):
        raise ValueError('incomplete or misaligned 15m history')
    return rows


def _double(rows, i):
    return rows[i]['volume'] >= 2*median(b['volume'] for b in rows[i-96:i])


def _shock(rows, i):
    return rows[i]['close']/rows[i-4]['close']-1


def _cross(now, prior, threshold):
    if now >= threshold > prior:
        return 1
    if now <= -threshold < prior:
        return -1
    return 0


def _fade(rates, t):
    if t not in rates:
        return 0
    history = sorted(abs(r) for u,r in rates.items() if t-7*DAY <= u < t)
    if len(history) < 21 or not all(isfinite(x) for x in history+[rates[t]]):
        raise ValueError('insufficient funding history')
    cutoff = max(.0001, history[ceil(.9*len(history))-1])
    return -1 if rates[t] >= cutoff else 1 if rates[t] <= -cutoff else 0


def signals(key, coin, panel, start, end):
    if coin not in COINS[key] or start%BAR or end%BAR or start>=end:
        raise ValueError('invalid market or interval')
    first = start-8*DAY
    bars, rates = panel[coin]
    rows = _history(bars, first, end)
    if key=='relative':
        btc = _history(panel['BTC'][0], first, end)
        def excess(i):
            return rows[i]['close']/rows[i-16]['close'] - btc[i]['close']/btc[i-16]['close']
    if key=='spread':
        other = _history(panel['BINANCE'][0], first, end)
        ratio = [a['close']/b['close'] for a,b in zip(rows, other)]
        def gap(i):
            return ratio[i]-median(ratio[i-96:i])
    hits = {}
    for t in range(start, end, BAR):
        i = (t-first)//BAR-1
        b = rows[i]
        side = 0
        if key=='funding':
            side = _fade(rates, t-BAR)
        elif key=='flush':
            move = _shock(rows, i-1)
            if abs(move)>=.015 and _double(rows, i-1):
                if move<0 and b['close']>max(b['open'], rows[i-1]['close']):
                    side = 1
                elif move>0 and b['close']<min(b['open'], rows[i-1]['close']):
                    side = -1
        elif key=='volume':
            if _double(rows, i):
                if b['close']>max(x['high'] for x in rows[i-24:i]):
                    side = 1
                elif b['close']<min(x['low'] for x in rows[i-24:i]):
                    side = -1
        elif key=='relative':
            side = _cross(excess(i), excess(i-1), .015)
            if side*(b['close']-rows[i-16]['close']) <= 0:
                side = 0
        else:
            side = -_cross(gap(i), gap(i-1), .0005)
        if side:
            hits[t] = side
    return hits
