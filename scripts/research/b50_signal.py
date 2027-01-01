"""Signal for a closed Sunday. Input files are date,open,close without a header."""
import csv
import math
import sys
from datetime import date, timedelta
from statistics import mean


def check(path, sunday):
    if sunday.weekday() != 6:
        raise ValueError("Sunday required")
    start = sunday - timedelta(days=199)
    values = {}
    with open(path) as f:
        for day, _, c in csv.reader(f):
            d = date.fromisoformat(day)
            if start <= d <= sunday:
                if d in values or not math.isfinite(float(c)) or float(c) <= 0:
                    raise ValueError("Invalid close or duplicate")
                values[d] = float(c)
    if len(values) != 200:
        raise ValueError("Incomplete history")
    c, c50, sma = values[sunday], values[sunday-timedelta(days=50)], mean(values.values())
    return c, c50, sma, c > c50 and c > sma


if __name__ == '__main__':
    day, btc, eth = sys.argv[1:]
    rows = [check(path, date.fromisoformat(day)) for path in (btc, eth)]
    for sym, row in zip(['BTC','ETH'], rows):
        print(sym, day, 'C C50 SMA200 pass', *row)
    print('INVESTIERT' if all(row[-1] for row in rows) else 'CASH')
