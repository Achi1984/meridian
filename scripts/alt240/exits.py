"""V12.75–77, paired long exits for a 1,000 USDT reference notional.

Only completed 15m candles can trigger an exit. Execute at the next open,
never later than j. Net marks include entry fee, estimated exit fee and
funding through the current open. Stress doubles fees/slippage on the
same fills. The baseline blocks re-entry through the holding period.

protectN arms at N percent net, exits on giving back half the peak net gain.
atr arms at 1 percent net, ratchets a floor at the running peak net return
less twice the current 14-bar simple mean true range divided by entry.
partial sells half once at 2 percent net and holds the remainder until j.
Gaps can produce losses after a trigger.
"""
from math import fsum

from study import FEE, settle

LEVELS = {'protect1': .01, 'protect1.5': .015, 'protect2': .02, 'protect3': .03}
MODES = ('fixed', *LEVELS, 'atr', 'partial')


def atr14(bars, k):
    if k < 14:
        raise ValueError('ATR needs 14 ranges and their preceding close')
    return fsum(max(bars[t]['high'], bars[t-1]['close']) -
                min(bars[t]['low'], bars[t-1]['close'])
                for t in range(k-13, k+1)) / 14


def evaluate(bars, rates, i, j):
    if not 14 <= i < j < len(bars):
        raise ValueError('missing ATR history or incomplete trade')
    entry = bars[i]['open']
    peak = funded = 0.
    floor = float('-inf')
    exits = {}
    for k in range(i, j-1):
        bar = bars[k]
        if k > i:
            funded += bar['open'] * rates.get(bar['time'], 0.)
        x = bar['close']
        net = (x - entry - FEE*(entry+x) - funded) / entry
        peak = max(peak, net)
        for name, threshold in LEVELS.items():
            if peak >= threshold and net <= peak/2:
                exits.setdefault(name, k+1)
        if peak >= .01 and 'atr' not in exits:
            floor = max(floor, peak - 2*atr14(bars, k)/entry)
            if net <= floor:
                exits['atr'] = k+1
        if net >= .02:
            exits.setdefault('partial', k+1)

    base = settle(bars, rates, i, j)
    rows = {}
    for mode in MODES:
        t = exits.get(mode, j)
        data = settle(bars, rates, i, t) if t < j else base
        if mode == 'partial' and t < j:
            data = {key: (value + base[key])/2 for key, value in data.items()}
        rows[mode] = dict(**data, early_exit=t < j, ref=base['net'], at=bars[i]['time'])
    return rows
