"""O1: counter-trend on overheating / capitulation (price + open interest + funding).

Pre-registered in issue #2105 (comment 7806843550, 17.12.2026). Paper research only.
Signal at close t, entry at open t+1, stop 2xATR(14) from signal close, time exit at the open
5 days after entry. Risk 0.6 %, leverage <= 2, costs 1/10/1 bps per side, funding included.
"""
import datetime as dt
import json

from d2_funding import COST, LEV, RISK, atr, load
from d2_oi_filter import FIRST, LAST, load_oi

COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX", "BNB", "ADA", "LINK"]
HOLD = 5
SPLIT = FIRST + dt.timedelta(days=int(0.7 * (LAST - FIRST).days))


def day_of(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).date()


def signal(bars, oi, i):
    d, d7 = day_of(bars[i][0]), day_of(bars[i - 7][0])
    if d not in oi or d7 not in oi or i < 15:
        return 0
    ret7 = bars[i][4] / bars[i - 7][4] - 1
    oi7 = oi[d] / oi[d7] - 1
    fund = sum(b[5] for b in bars[i - 2:i + 1]) / 3 * 365
    if ret7 > 0.15 and oi7 > 0.25 and fund > 0.20:
        return -1
    if ret7 < -0.15 and oi7 < -0.20 and fund < 0:
        return 1
    return 0


def run(bars, oi, cost_mult=1.0):
    trades, pos, pending = [], None, None
    for i in range(16, len(bars)):
        d, o, h, l, c, f = bars[i]
        if pending and pos is None:
            side, stop = pending
            dist = abs(o - stop) / o
            if dist > 0 and (side == 1 and stop < o or side == -1 and stop > o):
                frac = min(RISK / dist, LEV)
                pos = {"side": side, "entry": o, "stop": stop, "frac": frac, "i": i, "fund": 0.0,
                       "day": day_of(d)}
        pending = None
        if pos:
            s = pos["side"]
            exit_px = None
            if i - pos["i"] >= HOLD:
                exit_px = o
            elif (s == 1 and l <= pos["stop"]) or (s == -1 and h >= pos["stop"]):
                exit_px = min(o, pos["stop"]) if s == 1 else max(o, pos["stop"])
            if exit_px is None:
                pos["fund"] -= s * pos["frac"] * f
                continue
            r = s * (exit_px / pos["entry"] - 1) * pos["frac"] - pos["frac"] * COST * cost_mult + pos["fund"]
            trades.append({"day": pos["day"].isoformat(), "side": s, "r": r})
            pos = None
            if i - 0 >= 0:
                pass
        if pos is None:
            sg = signal(bars, oi, i)
            if sg:
                pending = (sg, c - sg * 2 * atr(bars, i))
    return trades


def summ(tr):
    gp, gl = sum(t["r"] for t in tr if t["r"] > 0), -sum(t["r"] for t in tr if t["r"] < 0)
    return {"n": len(tr), "sum_pct": round(100 * sum(t["r"] for t in tr), 2), "pf": round(gp / gl, 2) if gl else None}


def main():
    allt, allx2, per = [], [], {}
    for c in COINS:
        bars = [b for b in load(c + "USDT") if FIRST <= day_of(b[0]) <= LAST]
        oi = load_oi(c + "USDT")
        tr, x2 = run(bars, oi), run(bars, oi, cost_mult=2.0)
        for t in tr:
            t["coin"] = c
        allt += tr
        allx2 += x2
        per[c] = summ(tr)
    t1 = [t for t in allt if t["day"] < SPLIT.isoformat()]
    t2 = [t for t in allt if t["day"] >= SPLIT.isoformat()]
    s1, s2, sx = summ(t1), summ(t2), summ(allx2)
    pos_coins = sum(1 for v in per.values() if v["sum_pct"] > 0)
    gate = (s1["sum_pct"] > 0 and (s1["pf"] or 0) >= 1.1 and s2["sum_pct"] > 0 and (s2["pf"] or 0) >= 1.2
            and sx["sum_pct"] >= 0 and len(allt) >= 30 and pos_coins >= 5)
    res = {"split": SPLIT.isoformat(), "T1": s1, "T2": s2, "cost2_all": sx, "all": summ(allt),
           "short_only": summ([t for t in allt if t["side"] == -1]),
           "long_only": summ([t for t in allt if t["side"] == 1]),
           "per_coin": per, "positive_coins": pos_coins, "gate": gate, "trades": allt}
    print(json.dumps(res, indent=1))
    with open("summary.md", "a") as f:
        f.write("\n### O1 Überhitzung/Kapitulation (vorregistriert #2105)\n\n```\n"
                + json.dumps({k: v for k, v in res.items() if k != "trades"}, indent=1) + "\n```\n")


if __name__ == "__main__":
    main()
