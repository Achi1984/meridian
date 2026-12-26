"""M17.06: local exploratory screen. No API, orders, clock or parameter fitting."""
import gzip
import json
from datetime import datetime, timezone
from math import isfinite
from statistics import median, fmean

from study import pinned, PRICES, PINS

STEP = 14400000
START, END = 1577836800000, 1704067200000  # [2020, 2024) UTC
MARKETS = ('BTC-USDT', 'ETH-USDT')
RULES = {
    'rebound': ('24h <= -5%', 'Überreaktion nach starkem Abverkauf'),
    'surge': ('24h >= 5%, Volumen > 2 x Median der 42 Vorperioden', 'Kaufdruck hält an'),
    'lag': ('24h-Rückstand zum Partner >= 4 Prozentpunkte', 'Relative Preislücke schließt sich'),
    'lead': ('Partner 24h >= 4%, eigener Markt 0 bis 2%', 'Verzögerte Reaktion auf den Partner'),
    'weekend': ('Sa/So UTC am Kerzenschluss, 24h <= -3%', 'Wochenendverkauf läuft aus'),
}


def stamp(ms):
    return datetime.fromtimestamp(ms/1000, timezone.utc)


def load():
    raw = json.loads(gzip.decompress(pinned(PRICES)))['candles']
    data = {}
    for symbol in MARKETS:
        bars = [b for b in raw[symbol] if START <= b['openTime'] < END]
        validate(bars)
        data[symbol] = bars
    return data


def validate(bars):
    if len(bars) != (END-START)//STEP:
        raise ValueError('incomplete archive')
    for i, b in enumerate(bars):
        if b['openTime'] != START+i*STEP or b['closed'] is not True:
            raise ValueError('time or completion')
        for field in ('open', 'close', 'quoteVolume'):
            x = b[field]
            if type(x) not in (int,float) or not isfinite(x) or x < 0 or (field != 'quoteVolume' and x == 0):
                raise ValueError(field)


def triggers(own, partner, i):
    """Uses the just completed bar and its history only."""
    if i < 42:
        return set()
    a = own[i]['close']/own[i-6]['close']-1
    b = partner[i]['close']/partner[i-6]['close']-1
    signal = stamp(own[i]['openTime']+STEP)
    out = set()
    if a <= -.05:
        out.add('rebound')
    if a >= .05 and own[i]['quoteVolume'] > 2*median(x['quoteVolume'] for x in own[i-42:i]):
        out.add('surge')
    if b-a >= .04:
        out.add('lag')
    if b >= .04 and 0 <= a <= .02:
        out.add('lead')
    if signal.weekday() >= 5 and a <= -.03:
        out.add('weekend')
    return out


def trade(bars, i):
    entry = i+2
    end = entry+6
    px = bars[entry]['open']
    exit_i = next((j for j in range(entry+1, end+1) if bars[j]['open'] <= .97*px), end)
    ratio = bars[exit_i]['open']/px
    hold = bars[end]['open']/px
    cost = .001*(1+ratio)
    return dict(signal=stamp(bars[i]['openTime']+STEP).isoformat(),
                entry=stamp(bars[entry]['openTime']).isoformat(),
                exit=stamp(bars[exit_i]['openTime']).isoformat(),
                entry_px=px, exit_px=bars[exit_i]['open'], gross=ratio-1,
                cost=cost, net=ratio-1-cost, stress=ratio-1-2*cost,
                hold_net=hold-1-.001*(1+hold),
                zero_execution=any(not bars[j]['quoteVolume'] for j in range(entry,end+1)))


def scan(data):
    findings = []
    for symbol in MARKETS:
        other = next(k for k in MARKETS if k != symbol)
        own, partner = data[symbol], data[other]
        validate(own)
        validate(partner)
        # All eligible start times, overlapping by design: descriptive baseline only.
        indices = range(42, len(own)-8)
        baseline = fmean(trade(own, i)['net'] for i in indices)
        flags = {i: triggers(own,partner,i) for i in indices}
        for rule in RULES:
            rows, blocked, next_open = [], 0, ''
            for i in indices:
                if rule not in flags[i]:
                    continue
                t = trade(own, i)
                if t['entry'] < next_open:
                    blocked += 1
                    continue
                next_open = t['exit']
                t['zero_context'] = any(not b['quoteVolume'] for b in own[i-42:i+1]+partner[i-42:i+1])
                rows.append(t)
            findings.append(dict(symbol=symbol, partner=other, rule=rule, baseline=baseline,
                                 blocked=blocked, trades=rows))
    return findings
