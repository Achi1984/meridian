"""D2 Donchian 20/10 Long+Short (1D) replica with real Binance funding.

Paper research only. Verifies the funding drag of the running cubrik demo agent.
Rules mirror the agent instruction (cubrik id 6b217186a458e343a960e5b7):
- Long when close >= highest close of last 20 bars (incl.), short when close <= lowest close of last 20.
- Entry next open. Stop 2 x ATR(14) from signal close, fixed.
- Exit long when close <= lowest close of last 10 (incl.), short mirror; exit next open.
- Risk 0.6 % of equity per trade, max 2x notional. Costs 1/10/1 bps per side.
- Funding: position pays side * notional * rate at each settlement held.
"""
import csv
import datetime as dt
import io
import json
import sys
import urllib.request
import zipfile

COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX"]
START, END = (2021, 1), (2026, 11)
COST = 2 * (1 + 10 + 1) / 1e4  # round trip
RISK, LEV = 0.006, 2.0
KL = "https://data.binance.vision/data/futures/um/monthly/klines/{s}/1d/{s}-1d-{y}-{m:02d}.zip"
FR = "https://data.binance.vision/data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{y}-{m:02d}.zip"


def months():
    y, m = START
    while (y, m) <= END:
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def fetch_rows(tpl, sym):
    for y, m in months():
        url = tpl.format(s=sym, y=y, m=m)
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                z = zipfile.ZipFile(io.BytesIO(r.read()))
        except Exception as e:
            print(f"skip {url}: {e}", file=sys.stderr)
            continue
        for name in z.namelist():
            for row in csv.reader(io.TextIOWrapper(z.open(name))):
                if row and row[0].isdigit():
                    yield row


def ms(t):
    t = int(t)
    return t // 1000 if t > 10**14 else t


def load(sym):
    k = {}
    for r in fetch_rows(KL, sym):
        k[ms(r[0])] = tuple(float(x) for x in r[1:5])  # o h l c
    f = {}
    for r in fetch_rows(FR, sym):
        day = ms(r[0]) // 86400000 * 86400000
        f[day] = f.get(day, 0.0) + float(r[2])
    days = sorted(k)
    return [(d, *k[d], f.get(d, 0.0)) for d in days]


def atr(bars, i, n=14):
    trs = []
    for j in range(i - n + 1, i + 1):
        _, o, h, l, c, _ = bars[j]
        pc = bars[j - 1][4]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return sum(trs) / n


def run(bars, with_funding=True, cost_mult=1.0, allow=None, n=20, m=10, *, events=None):
    eq, pos, trades = 1.0, None, []
    pending = None  # ("open", side, stop) or ("close",)
    for i in range(max(n, m, 15) + 1, len(bars)):
        d, o, h, l, c, fund = bars[i]
        # execute pending order at open
        if pending:
            if pending[0] == "open" and pos is None:
                side, stop = pending[1], pending[2]
                dist = abs(o - stop) / o
                if dist > 0 and (side == 1 and stop < o or side == -1 and stop > o):
                    frac = min(RISK / dist, LEV)
                    pos = {"side": side, "entry": o, "stop": stop, "frac": frac, "eq0": eq, "fund": 0.0, "d": d}
                    if events is not None:
                        events.append((d, "entry", pos["side"], pos["entry"], pos["stop"]))
                    eq -= eq * frac * COST * cost_mult / 2
            elif pending[0] == "close" and pos:
                if events is not None:
                    events.append((d, "exit_at_open", pos["side"], pos["entry"], pos["stop"]))
                eq = close(pos, o, eq, trades, cost_mult)
                pos = None
            pending = None
        if pos:
            if with_funding:
                f = pos["side"] * pos["frac"] * pos["eq0"] * fund
                eq -= f
                pos["fund"] += f
            hit = (pos["side"] == 1 and l <= pos["stop"]) or (pos["side"] == -1 and h >= pos["stop"])
            if hit:
                px = min(o, pos["stop"]) if pos["side"] == 1 else max(o, pos["stop"])
                if events is not None:
                    events.append((d, "stop", pos["side"], pos["entry"], pos["stop"]))
                eq = close(pos, px, eq, trades, cost_mult)
                pos = None
                continue
        closes20 = [b[4] for b in bars[i - n + 1:i + 1]]
        closes10 = [b[4] for b in bars[i - m + 1:i + 1]]
        if pos:
            if (pos["side"] == 1 and c <= min(closes10)) or (pos["side"] == -1 and c >= max(closes10)):
                pending = ("close",)
            continue
        up, dn = c >= max(closes20), c <= min(closes20)
        if up != dn:
            side = 1 if up else -1
            if allow is not None and not allow(d, side):
                continue
            a = atr(bars, i)
            pending = ("open", side, c - side * 2 * a)
    run.last_pos = pos
    # A close signal on the last bar has no execution price yet.
    run.pending_exit = pending == ("close",)
    return eq, trades


def close(pos, px, eq, trades, cost_mult):
    r = pos["side"] * (px / pos["entry"] - 1) * pos["frac"]
    pnl = pos["eq0"] * r
    eq += pnl - (pos["eq0"] * pos["frac"] * COST * cost_mult / 2)
    trades.append({"d": pos["d"], "r": r, "fund": pos["fund"] / pos["eq0"]})
    return eq


def seg(bars, a, b, **kw):
    eq, tr = run(bars[a:b], **kw)
    gp = sum(t["r"] for t in tr if t["r"] > 0)
    gl = -sum(t["r"] for t in tr if t["r"] < 0)
    return {"n": len(tr), "ret": round((eq - 1) * 100, 2), "pf": round(gp / gl, 2) if gl else None,
            "fund_pct": round(100 * sum(t["fund"] for t in tr), 2)}


def main():
    out, lines = {}, ["\n### D2 Donchian mit echtem Funding (Binance)\n",
                      "| Coin | T1 ohne / mit Funding | T2 ohne / mit Funding | Funding-Kosten gesamt | Trades |",
                      "|---|---|---|---|---|"]
    for c in COINS:
        bars = load(c + "USDT")
        cut = int(len(bars) * 0.7)
        r = {}
        for name, a, b in (("T1", 0, cut), ("T2", cut - 21, len(bars)), ("ALL", 0, len(bars))):
            r[name] = {"no_fund": seg(bars, a, b, with_funding=False), "fund": seg(bars, a, b, with_funding=True)}
        out[c] = r
        t1, t2, al = r["T1"], r["T2"], r["ALL"]
        lines.append(f"| {c} | {t1['no_fund']['ret']}% / {t1['fund']['ret']}% | {t2['no_fund']['ret']}% / "
                     f"{t2['fund']['ret']}% | {al['fund']['fund_pct']}% | {al['fund']['n']} |")
    print(json.dumps(out, indent=1))
    lines.append("\nFunding-Kosten = Summe der gezahlten (+) bzw. erhaltenen (-) Funding-Zahlungen in % des Kontos.")
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
