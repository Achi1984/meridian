"""P2 Listing-Short (pre-registered in issue #2105, 18.12.2026). Paper research only.

Short newly listed Binance USDT-M perps, with real funding. Delisted symbols stay in the archive,
so the sample has no survivor bias from delistings.
- Universe: every USDT-M perp in data.binance.vision whose first monthly 1d file is 2021-02 or later and
  at least 2 months before the data end. Excluded: symbols with "_", stablecoin pairs.
- Listing day = first daily kline (day 0). Entry short at the open of day 2.
- Stop fixed 40 % above entry (intrabar, exit at max(open, stop)). Otherwise exit at the close of
  day 2 + HOLD - 1 (main HOLD = 30, variants 14 and 60).
- Risk 0.6 % of the account to the stop (= 1.5 % notional), costs 1/10/1 bps per side (x2, x3 stress).
Portfolio = sum of net returns in % of the account; also the median price move per trade.
Split 70/30 by listing date (T1/T2).
"""
import csv
import io
import json
import re
import statistics
import sys
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

import d2_funding as base

S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
PREFIX = "data/futures/um/monthly/klines/"
STABLE = {"USDCUSDT", "FDUSDUSDT", "TUSDUSDT", "BUSDUSDT", "USDPUSDT", "DAIUSDT", "EURUSDT", "USDEUSDT"}
STOP, ENTRY_DAY, RISK, LAST = 0.40, 2, 0.006, (2026, 10)


def s3_list(prefix, delimiter="/"):
    keys, prefixes, marker = [], [], ""
    while True:
        q = urllib.parse.urlencode({"prefix": prefix, "delimiter": delimiter, "marker": marker})
        with urllib.request.urlopen(f"{S3}?{q}", timeout=60) as r:
            xml = r.read().decode()
        keys += re.findall(r"<Key>([^<]+)</Key>", xml)
        prefixes += re.findall(r"<Prefix>([^<]+)</Prefix>", xml)[1:]
        if "<IsTruncated>true</IsTruncated>" not in xml:
            return keys, prefixes
        nxt = re.findall(r"<NextMarker>([^<]+)</NextMarker>", xml)
        marker = nxt[0] if nxt else (keys or prefixes)[-1]


def first_month(sym):
    keys, _ = s3_list(f"{PREFIX}{sym}/1d/", delimiter="")
    months = sorted({(int(m[0]), int(m[1])) for m in re.findall(r"-1d-(\d{4})-(\d{2})\.zip$", "\n".join(keys), re.M)})
    return months[0] if months else None


def load_first(sym, start, n_months=4):
    """Daily bars + daily funding sum for the first n_months after listing (thread-safe, own month list)."""
    y, m = start
    months = []
    for _ in range(n_months):
        months.append((y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1

    def rows(tpl):
        for yy, mm in months:
            url = tpl.format(s=sym, y=yy, m=mm)
            try:
                with urllib.request.urlopen(url, timeout=60) as r:
                    z = zipfile.ZipFile(io.BytesIO(r.read()))
            except Exception:
                continue
            for name in z.namelist():
                for row in csv.reader(io.TextIOWrapper(z.open(name))):
                    if row and row[0].isdigit():
                        yield row
    k = {base.ms(r[0]): tuple(float(x) for x in r[1:5]) for r in rows(base.KL)}
    f = {}
    for r in rows(base.FR):
        day = base.ms(r[0]) // 86400000 * 86400000
        f[day] = f.get(day, 0.0) + float(r[2])
    return [(d, *k[d], f.get(d, 0.0)) for d in sorted(k)]


def trade(bars, hold, cost_mult):
    if len(bars) < ENTRY_DAY + 2:
        return None
    e = bars[ENTRY_DAY][1]
    if e <= 0:
        return None
    last = ENTRY_DAY + hold - 1
    if last > len(bars) - 1:
        return None  # not enough history after the listing
    stop, frac, fund = e * (1 + STOP), min(RISK / STOP, 2.0), 0.0
    for j in range(ENTRY_DAY, last + 1):
        _, o, h, l, c, f = bars[j]
        fund += -frac * f
        if h >= stop:
            px = max(o, stop)
            break
        px = c
    move = -(px / e - 1)
    return {"d": bars[0][0], "x": bars[j][0], "move": move, "r": move * frac - frac * base.COST * cost_mult - fund}


def stats(tr):
    gp = sum(t["r"] for t in tr if t["r"] > 0)
    gl = -sum(t["r"] for t in tr if t["r"] < 0)
    return {"n": len(tr), "ret": round(100 * (gp - gl), 2), "pf": round(gp / gl, 2) if gl else None,
            "win": round(100 * sum(t["r"] > 0 for t in tr) / len(tr), 1) if tr else None,
            "medianMove": round(100 * statistics.median([t["move"] for t in tr]), 1) if tr else None,
            "stopped": sum(t["move"] <= -STOP + 1e-9 for t in tr)}


def main():
    _, prefixes = s3_list(PREFIX)
    syms = [p[len(PREFIX):].strip("/") for p in prefixes]
    syms = [s for s in syms if s.endswith("USDT") and "_" not in s and s not in STABLE]
    with ThreadPoolExecutor(16) as ex:
        firsts = dict(zip(syms, ex.map(lambda s: first_month(s), syms)))
    new = {s: fm for s, fm in firsts.items() if fm and (2021, 2) <= fm <= LAST}
    print(f"{len(syms)} symbols, {len(new)} listings in range", file=sys.stderr)
    with ThreadPoolExecutor(16) as ex:
        bars = dict(zip(new, ex.map(lambda s: load_first(s, new[s]), new)))
    bars = {s: b for s, b in bars.items() if b}
    order = sorted(bars, key=lambda s: bars[s][0][0])
    split = bars[order[int(len(order) * 0.7)]][0][0]
    out = {"listings": len(bars), "split": split}
    lines = ["\n### P2 Listing-Short (vorregistriert #2105)\n",
             f"Neue Listings mit Daten: {len(bars)} · Split T1/T2 am Listing {split}\n",
             "| Haltedauer | T1 % (PF, n) | T2 % (PF, n) | gesamt % | Trefferquote % | Median-Kursbewegung % | ausgestoppt | Kosten×2 % | Kosten×3 % |",
             "|---|---|---|---|---|---|---|---|---|"]
    for hold in (30, 14, 60):
        def run(cm):
            return [t for t in (trade(bars[s], hold, cm) for s in order) if t]
        tr = run(1.0)
        t1, t2, a = stats([t for t in tr if t["d"] < split]), stats([t for t in tr if t["d"] >= split]), stats(tr)
        x2, x3 = stats(run(2.0)), stats(run(3.0))
        out[hold] = {"T1": t1, "T2": t2, "all": a, "cost2": x2, "cost3": x3}
        lines.append(f"| {hold} Tage{' (Haupt)' if hold == 30 else ''} | {t1['ret']} ({t1['pf']}, {t1['n']}) | "
                     f"{t2['ret']} ({t2['pf']}, {t2['n']}) | {a['ret']} | {a['win']} | {a['medianMove']} | {a['stopped']} | "
                     f"{x2['ret']} | {x3['ret']} |")
    m = out[30]
    ok = (m["T1"]["ret"] > 0 and (m["T1"]["pf"] or 0) >= 1.2 and m["T2"]["ret"] > 0 and (m["T2"]["pf"] or 0) >= 1.2
          and m["cost2"]["ret"] >= 0 and m["T2"]["n"] >= 40 and out[14]["all"]["ret"] > 0 and out[60]["all"]["ret"] > 0)
    out["passed"] = ok
    lines.append(f"\n**Gate P2: {'BESTANDEN' if ok else 'NICHT bestanden'}**")
    print(json.dumps(out, indent=1))
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
