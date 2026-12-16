"""D2 Donchian 20/10 Long+Short executor for the OKX EEA *demo* account (paper only).

Deterministic counterpart of the cubrik D2 agent (issue #2105): the same rules, computed in code.
- Only the demo endpoint: every request carries x-simulated-trading: 1 (okx_demo_preflight.request).
- Refuses to run if the API key can withdraw.
- Trades only USDC-margined X-Perps of BTC, ETH, SOL, XRP, DOGE, AVAX that exist on the demo account.
- Signal on the last *closed* UTC daily candle of the coin's USD index (OKX index candles).
- Entry: close >= highest close(20) -> long; close <= lowest close(20) -> short (both -> nothing).
- Stop: 2 x ATR(14, simple mean of true range) from the signal close, attached at entry, never moved.
- Exit: long when close <= lowest close(10), short when close >= highest close(10); market, reduce-only.
- Size: 0.6 % of equity risked to the stop, notional capped at 2x equity, own margin cap 20 %.
- Modes: MODE=dry (default, sends nothing), MODE=live (demo orders), MODE=kill (close all managed positions).
Writes a JSON report (path from argv[1]).
"""
import json
import os
import sys
from datetime import datetime, timezone
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from okx_demo_preflight import HOST, NAMES, PreflightError, VenueError, get, request  # noqa: E402

COINS = ("BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX")
RISK, MAX_LEV, MARGIN_CAP = Decimal("0.006"), Decimal("2"), Decimal("0.20")
ENTRY_N, EXIT_N, ATR_N, ATR_MULT = 20, 10, 14, Decimal("2")
TAG = "MD2"


def post(path, credentials, body):
    return request("POST", path, credentials, json.dumps(body, separators=(",", ":")))


def instruments(credentials):
    rows = get("/api/v5/account/instruments", credentials, instType="FUTURES")
    found = {}
    for coin in COINS:
        cands = [r for r in rows if r["instId"].startswith(coin + "-USD_UM_XPERP") and r.get("state") == "live"]
        if cands:
            found[coin] = sorted(cands, key=lambda r: r["instId"])[0]
    return found


def closed_daily(credentials, coin):
    # Signals from the coin's USD index (deep, clean data); the thin demo X-Perp is only used for execution.
    rows = get("/api/v5/market/index-candles", credentials, instId=coin + "-USD", bar="1Dutc", limit="60")
    bars = [r for r in rows if len(r) > 5 and r[5] == "1"]  # confirm == "1": closed candle
    bars.sort(key=lambda r: int(r[0]))
    return [(int(r[0]), Decimal(r[1]), Decimal(r[2]), Decimal(r[3]), Decimal(r[4])) for r in bars]


def signal(bars):
    if len(bars) < max(ENTRY_N, ATR_N + 1):
        return None
    closes = [b[4] for b in bars]
    c = closes[-1]
    up, dn = c >= max(closes[-ENTRY_N:]), c <= min(closes[-ENTRY_N:])
    trs = []
    for i in range(len(bars) - ATR_N, len(bars)):
        _, _, h, l, _ = bars[i]
        pc = bars[i - 1][4]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    atr = sum(trs) / ATR_N
    return {"close": c, "day": datetime.fromtimestamp(bars[-1][0] / 1000, timezone.utc).date().isoformat(),
            "long": up and not dn, "short": dn and not up, "atr": atr,
            "exitLong": c <= min(closes[-EXIT_N:]), "exitShort": c >= max(closes[-EXIT_N:])}


def round_down(value, step):
    return (value / step).to_integral_value(rounding=ROUND_DOWN) * step


def main(out):
    mode = os.environ.get("MODE", "dry")
    if mode not in ("dry", "live", "kill"):
        sys.exit("MODE must be dry, live or kill")
    credentials = tuple(os.environ.get(n, "") for n in NAMES)
    if not all(credentials):
        sys.exit("Demo configuration missing")
    if HOST != "eea.okx.com":
        sys.exit("unexpected host")
    report = {"asOf": datetime.now(timezone.utc).isoformat(timespec="seconds"), "id": "MERIDIAN-D2-OKX-DEMO",
              "mode": mode, "venue": "OKX EEA demo (x-simulated-trading)", "actions": [], "notes": [], "positions": []}
    cfg = get("/api/v5/account/config", credentials)[0]
    perms = set(cfg["perm"].split(","))
    if "withdraw" in perms:
        sys.exit("refusing: key has withdraw permission")
    bal = get("/api/v5/account/balance", credentials)[0]
    equity = Decimal(bal.get("totalEq") or "0")
    report["equityUsd"] = str(equity)
    inst = instruments(credentials)
    report["instruments"] = {c: r["instId"] for c, r in inst.items()}
    missing = [c for c in COINS if c not in inst]
    if missing:
        report["notes"].append("keine X-Perp im Demo-Konto: " + ", ".join(missing))
    positions = {r["instId"]: r for r in get("/api/v5/account/positions", credentials, instType="FUTURES")
                 if Decimal(r.get("pos") or "0") != 0}
    own_margin = sum(Decimal(r.get("imr") or r.get("margin") or "0") for i, r in positions.items()
                     if i in report["instruments"].values())
    day = datetime.now(timezone.utc).strftime("%Y%m%d")

    def act(kind, coin, body):
        entry = {"coin": coin, "kind": kind, "body": body}
        if mode == "dry":
            entry["sent"] = False
        else:
            try:
                res = post("/api/v5/trade/order", credentials, body)
                entry.update(sent=True, ordId=res[0].get("ordId"), sCode=res[0].get("sCode"))
            except VenueError as e:
                entry.update(sent=False, error=str(e))
        report["actions"].append(entry)

    for coin, row in inst.items():
        iid = row["instId"]
        ct_val, lot, min_sz = Decimal(row["ctVal"]), Decimal(row["lotSz"]), Decimal(row["minSz"])
        pos = positions.get(iid)
        size = Decimal(pos["pos"]) if pos else Decimal(0)
        if pos:
            report["positions"].append({"coin": coin, "instId": iid, "pos": str(size), "avgPx": pos.get("avgPx"),
                                        "upl": pos.get("upl")})
        if mode == "kill":
            if size:
                act("kill-close", coin, {"instId": iid, "tdMode": pos.get("mgnMode", "cross"), "side": "sell" if size > 0 else "buy",
                                         "ordType": "market", "sz": str(abs(size)), "reduceOnly": True,
                                         "clOrdId": f"{TAG}{coin}{day}K"})
            continue
        sig = signal(closed_daily(credentials, coin))
        if not sig:
            report["notes"].append(f"{coin}: zu wenige geschlossene Tageskerzen")
            continue
        if size > 0 and sig["exitLong"] or size < 0 and sig["exitShort"]:
            act("exit", coin, {"instId": iid, "tdMode": pos.get("mgnMode", "cross"), "side": "sell" if size > 0 else "buy",
                               "ordType": "market", "sz": str(abs(size)), "reduceOnly": True,
                               "clOrdId": f"{TAG}{coin}{day}X"})
            continue
        if size or not (sig["long"] or sig["short"]):
            continue
        side = 1 if sig["long"] else -1
        stop = sig["close"] - side * ATR_MULT * sig["atr"]
        dist = abs(sig["close"] - stop)
        if equity <= 0 or not (Decimal("0.01") <= dist / sig["close"] <= Decimal("0.40")):
            report["notes"].append(f"{coin}: Stop-Abstand unplausibel ({dist / sig['close']:.2%}), kein Einstieg")
            continue
        qty_coin = min(equity * RISK / dist, equity * MAX_LEV / sig["close"])
        margin_room = equity * MARGIN_CAP - own_margin
        qty_coin = min(qty_coin, max(Decimal(0), margin_room) * MAX_LEV / sig["close"])
        contracts = round_down(qty_coin / ct_val, lot)
        if contracts < min_sz:
            report["notes"].append(f"{coin}: Größe unter Mindestmenge oder Margin-Limit erreicht")
            continue
        own_margin += contracts * ct_val * sig["close"] / MAX_LEV
        act("entry", coin, {"instId": iid, "tdMode": "cross", "side": "buy" if side > 0 else "sell",
                            "ordType": "market", "sz": str(contracts), "clOrdId": f"{TAG}{coin}{day}E",
                            "attachAlgoOrds": [{"slTriggerPx": str(stop.quantize(Decimal("0.00001"))),
                                                "slOrdPx": "-1", "slTriggerPxType": "last"}]})
        report["notes"].append(f"{coin}: Signal {'Long' if side > 0 else 'Short'} am {sig['day']}, "
                               f"Schluss {sig['close']}, Stop {stop.quantize(Decimal('0.0001'))}")
    with open(out, "w") as f:
        json.dump(report, f, indent=1, default=str)
    print(json.dumps(report, indent=1, default=str))
    if any(a.get("error") for a in report["actions"]):
        sys.exit(1)


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) > 1 else "okx-demo-d2.json")
    except PreflightError as error:
        sys.exit("Executor stopped: " + str(error))
