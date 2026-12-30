"""Codex submission. Caller supplies aligned, verified completed 15m candles."""
from statistics import median

RULE = ('R = Altcoin-Schlusskurs / BTC-Schlusskurs. Gegen einen 4-h-Schub von mindestens '
        '1,5 % im Verhältnis R handeln, sobald die unmittelbar folgende Viertelstunde '
        'mindestens 0,2 % zurückläuft und das mittlere Altcoin-Volumen der letzten '
        'vier Schubkerzen mindestens 1,4-mal den Median der vorigen 91 Kerzen erreicht.')


def codex(alt, btc):
    if len(alt) != 96 or len(btc) != 96:
        raise ValueError('96 complete bars required per leg')
    if any(a['time'] != b['time'] or a['time'] != alt[0]['time'] + i*900000
           for i, (a, b) in enumerate(zip(alt, btc))):
        raise ValueError('unsynchronized 15m history')

    def ratio(i):
        return alt[i]['close'] / btc[i]['close']

    shock = ratio(-2) / ratio(-18) - 1
    if abs(shock) < .015:
        return 0
    side = -1 if shock > 0 else 1
    if side * (ratio(-1) / ratio(-2) - 1) < .002:
        return 0
    typical = median(b['volume'] for b in alt[:-5])
    activity = sum(b['volume'] for b in alt[-5:-1]) / 4
    return side if typical > 0 and activity >= 1.4 * typical else 0
