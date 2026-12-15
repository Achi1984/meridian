"""Prospective paired BTC/ETH/SOL exit study on confirmed public OKX candles."""
import json
import time
from okx_rejection_paper import read

HOUR = 3_600_000
START = 1795968000000 // HOUR
END = START + 30 * 24
CAPITAL = 1000 / 3
def breakout(bars, t):
    end = t - 5
    ranges = []
    for block in range(4):
        window = [bars[end - 72 * block - i] for i in range(1, 73)]
        ranges.append((min(bar[2] for bar in window), max(bar[1] for bar in window)))
    widths = [high / low - 1 for low, high in ranges]
    low, high = ranges[0]
    close = bars[t - 2][3]
    if widths[0] < min(widths[1:]):
        if close > high:
            return 1, low
        if close < low:
            return -1, high
    return 0, 0


def replay(bars, funding, start, end, mode, cost):
    cash, quantity = CAPITAL, 0
    net = cash
    entries = 0
    pending = False
    for t in range(start, end):
        opening, high, low, close = bars[t]

        cash -= quantity * opening * funding.get(t, 0)
        if quantity and pending:
            pending = False
            ceiling = 3 if mode == "control" else 2
            if 0 < side * (opening - entry) < ceiling * risk:
                add = quantity / 2
                cash -= abs(add) * opening * cost
                average = (quantity * average + add * opening) / (quantity + add)
                quantity += add
                stop = average
        budget = yield (cash, quantity, net, entries)
        if budget is not None:
            side, stop = breakout(bars, t)
            risk = side * (opening - stop)
            if side and risk > 0:
                entries += 1
                quantity = side * min(.01 * budget / risk, budget / opening)
                cash -= abs(quantity) * opening * cost
                entry = average = opening
                pending = armed = partial = False
        if quantity:
            target = entry + side * risk * (3 if mode == "control" else 2)
            stop_hit = low <= stop if side > 0 else high >= stop
            take_hit = high >= target if side > 0 else low <= target
            amount = 0
            if stop_hit:
                price = min(opening, stop) if side > 0 else max(opening, stop)
                amount = quantity
            elif take_hit and not partial:
                price = target
                amount = quantity if mode == "control" else quantity / 2
                partial = True
                armed = True
                pending = False
            if amount:
                cash += amount * (price - average) - abs(amount) * price * cost
                quantity -= amount
            if quantity and partial:
                extreme = high if side > 0 else low
                stop = side * max(side * stop, side * average, side * extreme - risk)
            elif quantity and not armed and side * (close - entry) >= risk:
                pending = armed = True
                stop = entry
        net = cash
        if quantity:
            net += quantity * (close - average) - abs(quantity) * close * cost
    yield (cash, quantity, net, entries)



def observations(symbol, first, end, rates=False):
    data = {}
    cursor = end * HOUR
    while cursor > first * HOUR:
        if rates:
            rows = read("public/funding-rate-history", instId=symbol, after=cursor, limit=100)
        else:
            rows = read("market/history-candles", instId=symbol, after=cursor, bar="1H", limit=100)
        if not rows:
            break
        stamps = []
        for row in rows:
            stamp = int(row["fundingTime"] if rates else row[0])
            stamps.append(stamp)
            if first * HOUR <= stamp < end * HOUR:
                if stamp % HOUR:
                    raise ValueError("non-hourly timestamp")
                if rates:
                    data[stamp // HOUR] = float(row["realizedRate"])
                elif row[-1] == "1":
                    data[stamp // HOUR] = tuple(map(float,row[1:5]))
        oldest = min(stamps)
        if oldest >= cursor:
            raise ValueError("pagination stalled")
        cursor = oldest
    required = range(first, end) if not rates else (t for t in range(first,end) if t % 8 == 0)
    if any(t not in data for t in required):
        raise ValueError("missing observations for " + symbol)
    return data


def compare(bars, rates, start, end):
    models = [replay(bars,rates,start,end,mode,.0008) for mode in ("control","compound")]
    states = [next(model) for model in models]
    for t in range(start,end):
        budget = None
        if t % 4 == 1 and all(state[1] == 0 for state in states):
            budget = min(state[0] for state in states)
        states = [model.send(budget) for model in models]
    return states


def report(now):
    end = min(now // HOUR, END)
    accounts = {name: {"equity":0., "entries":0, "open":0} for name in ("fixed3R","partial2R")}
    for coin in ("BTC","ETH","SOL"):
        symbol = coin+"-USDT-SWAP"
        bars = observations(symbol, min(START,end)-300, end)
        rates = observations(symbol, min(START,end-8), end, True)
        for account, state in zip(accounts.values(), compare(bars,rates,START,end)):
            account["equity"] += state[2]
            account["open"] += int(state[1] != 0)
            account["entries"] += state[3]
    return dict(asOf=now, start=START*HOUR, evaluatedThrough=end*HOUR,
                phase="final" if end==END else "running" if end>START else "planned", accounts=accounts)


if __name__ == "__main__":
    print(json.dumps(report(int(time.time()*1000)), allow_nan=False))
