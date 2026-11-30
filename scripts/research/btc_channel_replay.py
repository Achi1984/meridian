"""BTC-USDT-SWAP daily breakout replay. UTC dates, paper execution, simulated funding."""
import argparse
import json
from datetime import date, datetime, time, timezone
from statistics import mean

from okx_rejection_paper import read

DAY = 86400000
WARMUP = 21


def candles(start, end):
    bars = {}
    cursor = end
    while cursor > start:
        rows = read("market/history-candles", instId="BTC-USDT-SWAP", bar="1Dutc", after=cursor, limit=300)
        if not rows:
            raise ValueError("incomplete daily history")
        oldest = min(int(row[0]) for row in rows)
        if oldest >= cursor:
            raise ValueError("daily pagination stalled")
        for ts, opening, high, low, close, *rest in rows:
            if rest[-1] == "1" and start <= int(ts) < end:
                bars[int(ts)] = tuple(map(float, (opening, high, low, close)))
        cursor = oldest
    return bars


def net_value(position, price, fee, slip):
    side = position["side"]
    fill = price * (1-side*slip)
    entry = position["entry"]
    return position["qty"] * (side*(fill-entry)-fee*(entry+fill)) - position["carry"]


def replay(bars, start, end, funding_per_day=0.0003, fee=0.0005, slip=0.0003):
    if start >= end or start % DAY or end % DAY or not 0 <= funding_per_day < 1:
        raise ValueError("invalid interval or funding charge")
    for t in range(start-WARMUP*DAY, end, DAY):
        o, h, l, c = bars[t]
        if not 0 < l <= min(o,c) <= max(o,c) <= h < float("inf"):
            raise ValueError(f"invalid OHLC at {t}")
    cash = peak = previous = 1000.
    drawdown = 0.
    position = None
    trades = []
    windows = []
    for t in range(start, end, DAY):
        opening, high, low, close = bars[t]
        history = [bars[t-i*DAY] for i in range(WARMUP, 0, -1)]
        prior, signal = history[:-1], history[-1]
        if position:
            position["carry"] += position["qty"] * opening * funding_per_day
            long_exit = signal[3] < min(row[2] for row in prior[-10:])
            short_exit = signal[3] > max(row[1] for row in prior[-10:])
            if (position["side"] == 1 and long_exit) or (position["side"] == -1 and short_exit):
                pnl = net_value(position, opening, fee, slip)
                cash += pnl
                trades.append(pnl)
                position = None
        if not position:
            side = 0
            if signal[3] > max(row[1] for row in prior):
                side = 1
            elif signal[3] < min(row[2] for row in prior):
                side = -1
            if side:
                atr = mean(max(row[1]-row[2], abs(row[1]-prev[3]), abs(row[2]-prev[3]))
                           for prev,row in zip(history, history[1:]))
                entry = opening*(1+side*slip)
                stop = entry-side*2*atr
                stop_fill = stop*(1-side*slip)
                risk = side*(entry-stop_fill) + fee*(entry+stop_fill)
                position = dict(side=side, entry=entry, stop=stop, carry=0.,
                                qty=min(cash/entry, cash*.005/risk))
        equity = cash
        if position:
            side, stop = position["side"], position["stop"]
            hit = low <= stop if side == 1 else high >= stop
            price = close
            if hit:
                price = min(opening,stop) if side == 1 else max(opening,stop)
            pnl = net_value(position, price, fee, slip)
            equity += pnl
            if hit:
                cash = equity
                trades.append(pnl)
                position = None
        peak = max(peak,equity)
        drawdown = max(drawdown,1-equity/peak)
        if (t+DAY-start) % (365*DAY) == 0 or t+DAY == end:
            windows.append(dict(endExclusive=t+DAY, netUSDT=equity-previous))
            previous = equity
    return dict(start=start, endExclusive=end, fundingChargePerDay=funding_per_day,
                feePerSide=fee, slipPerSide=slip, closed=len(trades), wins=sum(p>0 for p in trades),
                realizedUSDT=cash-1000, openUSDT=equity-cash, equityUSDT=equity,
                maxDailyCloseDrawdown=drawdown, bestClosedUSDT=max(trades,default=None), windows=windows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--end", type=date.fromisoformat, required=True, help="exclusive UTC date")
    parser.add_argument("--days", type=int, default=1095)
    parser.add_argument("--daily-funding-bps", type=float, default=3, help="adverse modeled charge on overnight notional")
    args = parser.parse_args()
    if args.days <= 0 or args.end > datetime.now(timezone.utc).date():
        parser.error("use positive days and an end date no later than today in UTC")
    end = int(datetime.combine(args.end,time.min,timezone.utc).timestamp()*1000)
    start = end-args.days*DAY
    print(json.dumps(replay(candles(start-WARMUP*DAY,end),start,end,args.daily_funding_bps/10000),indent=2,allow_nan=False))
