"""Funding regime monitor (research only, no orders).

Signals whether leverage demand has returned: 7-day mean funding, annualised, per coin.
TRIGGER when the median over the six coins of the current D2 demo strategy (cubrik agent and backtests
in #2105: BTC, ETH, SOL, XRP, DOGE, AVAX; not the older Kraken preflight list) exceeds 10 % p.a.
Threshold set by Christoph in chat on 17.12.2026 (documented in #2105). The trigger is only a hint to
re-test crypto ideas; it starts nothing. All six coins come from one source: if any coin fails, the
whole source is discarded and the next one is tried. Public endpoints only, no credentials.
"""
import datetime as dt
import json
import statistics
import sys
import urllib.request

COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX"]
THRESHOLD = 0.10
WINDOW = dt.timedelta(days=7)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "meridian-funding-regime"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def okx(coin, host):
    rows = fetch(f"https://{host}/api/v5/public/funding-rate-history?instId={coin}-USDT-SWAP&limit=100")["data"]
    return [(int(r["fundingTime"]), float(r["realizedRate"] or r["fundingRate"])) for r in rows]


def binance(coin):
    rows = fetch(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={coin}USDT&limit=100")
    return [(int(r["fundingTime"]), float(r["fundingRate"])) for r in rows]


SOURCES = [("OKX", lambda c: okx(c, "www.okx.com")), ("Binance", binance)]


def annualised(rows, now):
    recent = [(t, r) for t, r in rows if t >= (now - WINDOW).timestamp() * 1000]
    if len(recent) < 3:
        raise ValueError("too few funding points")
    ts = sorted(t for t, _ in recent)
    interval_h = statistics.median(b - a for a, b in zip(ts, ts[1:])) / 3600000 if len(ts) > 1 else 8
    return statistics.mean(r for _, r in recent) * (24 / interval_h) * 365


def main(out):
    now = dt.datetime.now(dt.timezone.utc)
    errors = []
    for name, fn in SOURCES:
        try:
            coins = {c: round(annualised(fn(c), now) * 100, 2) for c in COINS}
            break
        except Exception as e:  # source unreachable or incomplete -> next source
            errors.append(f"{name}: {type(e).__name__}: {e}")
    else:
        raise SystemExit("no funding source reachable: " + " | ".join(errors))
    med = statistics.median(coins.values())
    res = {"id": "MERIDIAN-FUNDING-REGIME", "asOf": now.isoformat(timespec="seconds"), "source": name,
           "window": "7d", "thresholdPctPa": THRESHOLD * 100, "medianPctPa": round(med, 2), "coins": coins,
           "trigger": med > THRESHOLD * 100, "sourceErrors": errors}
    with open(out, "w") as f:
        json.dump(res, f, indent=1)
    with open("summary.md", "a") as f:
        f.write(f"\n### Funding-Regime\n\nMedian 7 Tage: {med:.2f} % p.a. (Schwelle {THRESHOLD*100:.0f} %) · "
                f"Quelle {name} · {'AUSLÖSER' if res['trigger'] else 'kein Auslöser'}\n\n{json.dumps(coins)}\n")
    print(json.dumps(res))


if __name__ == "__main__":
    main(sys.argv[1])
