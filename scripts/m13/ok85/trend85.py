"""Frozen BTC price proxies, no funding. Signal at t uses opens strictly before t."""
import csv
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
START = date(2021, 12, 1)
END = date(2026, 11, 30)
DAY = timedelta(days=1)


def opens():
    prices = {}
    for i in range(8):
        with (HERE.parent / f'days{i}.csv').open() as f:
            for coin, d, price, *_ in csv.reader(f):
                if coin != 'BTCUSDT' or not '2021-10-22' <= d <= END.isoformat():
                    continue
                value = Decimal(price)
                if d in prices or not value.is_finite() or value <= 0:
                    raise ValueError(d)
                prices[d] = value
    expected = [(START + i*DAY).isoformat() for i in range(-40, (END-START).days+1)]
    if set(expected) != prices.keys():
        raise ValueError('incomplete BTC calendar')
    return {d: prices[d] for d in expected}


def build(prices):
    ordered = sorted(prices)
    values = [prices[d] for d in ordered]
    def sign(x):
        return int(x > 0) - int(x < 0)
    return {ordered[t]: (sign(4*sum(values[t-10:t]) - sum(values[t-40:t])),
                         sign(values[t-1] - values[t-21]))
            for t in range(40, len(ordered))}


def signals():
    return build(opens())


def proxy(prices, scores, column, bp):
    """Fixed entry notional, no compounding. Sell on flat or down, or final open."""
    trades = []
    fee = Decimal(bp) / 10000
    entry = None
    for d in sorted(scores):
        long = scores[d][column] > 0 and d < END.isoformat()
        if long and entry is None:
            entry = d
        elif not long and entry is not None:
            proceeds = 50*prices[d]/prices[entry]
            trades.append((entry, d, proceeds - 50 - (50+proceeds)*fee))
            entry = None
    if entry is not None:
        raise ValueError('missing final liquidation')
    return trades


def summary(trades):
    positive = sorted((p for _, _, p in trades if p > 0), reverse=True)
    total = sum(p for _, _, p in trades)
    top = sum(positive[:5])
    return dict(n=len(trades), winners=len(positive), net=total,
                positive=sum(positive), top1=max(positive, default=0), top5=top,
                share1=positive[0]/sum(positive) if positive else None,
                share5=top/sum(positive) if positive else None, ex5=total-top)


def main():
    prices = opens()
    scores = build(prices)
    rows = []
    for column, mode in enumerate(('sma10_40', 'mom20')):
        for bp in (10, 20):
            stats = summary(proxy(prices, scores, column, bp))
            rows.append(dict(mode=mode, bp=bp, **{
                k: format(v, '.10f') if isinstance(v, Decimal) else v
                for k, v in stats.items()}))
    with (HERE / 'btc.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
