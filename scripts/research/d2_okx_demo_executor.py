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
import time
from datetime import datetime, timezone
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from okx_demo_preflight import NAMES, PreflightError, VenueError, get, request  # noqa: E402

COINS = ("BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX")
RISK, MAX_LEV, MARGIN_CAP = Decimal("0.006"), Decimal("2"), Decimal("0.20")
ENTRY_N, EXIT_N, ATR_N, ATR_MULT = 20, 10, 14, Decimal("2")
TAG = "MD2"


def post(path, credentials, body):
    # Retries are safe for orders: every order carries a deterministic clOrdId that OKX rejects twice.
    payload = json.dumps(body, separators=(",", ":"))
    for delay in (2, 4, 0):
        try:
            return request("POST", path, credentials, payload)
        except VenueError:
            raise
        except (PreflightError, OSError):
            if not delay:
                raise
            time.sleep(delay)


def prefix(coin):
    return coin + "-USD_UM_XPERP"


def instruments(credentials, notes):
    rows = get("/api/v5/account/instruments", credentials, instType="FUTURES")
    found = {}
    for coin in COINS:
        cands = [r for r in rows if r["instId"].startswith(prefix(coin)) and r.get("state") == "live"]
        good = [r for r in cands if r.get("ctType") == "linear" and r.get("settleCcy") == "USDC"
                and r.get("ctValCcy") == coin]
        if cands and not good:
            notes.append(f"{coin}: X-Perp mit unerwarteten Kontraktdaten, nicht gehandelt")
        if good:
            found[coin] = sorted(good, key=lambda r: r["instId"])[0]
    return found


def coin_of(inst_id):
    return next((c for c in COINS if inst_id.startswith(prefix(c))), None)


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
    report = {"asOf": datetime.now(timezone.utc).isoformat(timespec="seconds"), "id": "MERIDIAN-D2-OKX-DEMO",
              "mode": mode, "venue": "OKX EEA demo (x-simulated-trading)", "actions": [], "notes": [],
              "errors": [], "positions": []}
    try:
        run(mode, credentials, report)
    except (PreflightError, OSError, KeyError, IndexError, ArithmeticError) as error:
        report["errors"].append(f"{type(error).__name__}: {error}")
    finally:
        with open(out, "w") as f:
            json.dump(report, f, indent=1, default=str)
        print(json.dumps(report, indent=1, default=str))
    if report["errors"] or any(a.get("error") for a in report["actions"]):
        sys.exit(1)


def run(mode, credentials, report):
    # The demo-only guarantee lives in okx_demo_preflight.request: fixed host eea.okx.com and
    # the x-simulated-trading header on every call. Live keys are rejected by OKX on that header.
    cfg = get("/api/v5/account/config", credentials)[0]
    perms = set(cfg["perm"].split(","))
    if "withdraw" in perms or "trade" not in perms:
        raise PreflightError("demo key must have trade permission and no withdraw permission")
    if cfg.get("posMode") != "net_mode":
        raise PreflightError("expects net position mode")
    bal = get("/api/v5/account/balance", credentials)[0]
    equity = Decimal(bal.get("totalEq") or "0")
    report["equityUsd"] = str(equity)
    positions = [r for r in get("/api/v5/account/positions", credentials, instType="FUTURES")
                 if Decimal(r.get("pos") or "0") != 0 and coin_of(r["instId"])]
    for r in positions:
        report["positions"].append({"coin": coin_of(r["instId"]), "instId": r["instId"], "pos": r["pos"],
                                    "avgPx": r.get("avgPx"), "upl": r.get("upl")})
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    hhmm = datetime.now(timezone.utc).strftime("%H%M")

    def act(kind, coin, body):
        entry = {"coin": coin, "kind": kind, "body": body}
        if mode == "dry":
            entry["sent"] = False
        else:
            try:
                res = post("/api/v5/trade/order", credentials, body)
                entry.update(sent=True, ordId=res[0].get("ordId"), sCode=res[0].get("sCode"))
            except (PreflightError, OSError, KeyError, IndexError) as e:
                entry.update(sent=False, error=f"{type(e).__name__}: {e}")
        report["actions"].append(entry)

    def close(kind, coin, r, suffix):
        size = Decimal(r["pos"])
        act(kind, coin, {"instId": r["instId"], "tdMode": r.get("mgnMode", "cross"),
                         "side": "sell" if size > 0 else "buy", "ordType": "market", "sz": str(abs(size)),
                         "reduceOnly": True, "clOrdId": f"{TAG}{coin}{day}{suffix}{r['instId'].split('-')[-1][-6:]}"})

    if mode == "kill":
        # every managed X-Perp position, whatever contract or state; then cancel their pending algo orders
        for r in positions:
            close("kill-close", coin_of(r["instId"]), r, "K" + hhmm)
        sent = sum(1 for a in report["actions"] if a.get("sent"))
        report["notes"].append(f"Not-Aus: {sent} von {len(positions)} Schließ-Order(s) angenommen")
        left = None
        try:
            left = [r for r in get("/api/v5/account/positions", credentials, instType="FUTURES")
                    if Decimal(r.get("pos") or "0") != 0 and coin_of(r["instId"])]
            report["notes"].append(f"Nach dem Not-Aus offene D2-Positionen: {len(left)}")
            if left:
                report["errors"].append("Not-Aus unvollständig: offene Positionen " + ", ".join(r["instId"] for r in left))
        except (PreflightError, OSError, KeyError) as e:
            report["errors"].append(f"Positionen nach Not-Aus nicht lesbar: {type(e).__name__}: {e}")
        if left is None:
            report["notes"].append("Stop-Orders bleiben stehen, weil der Positionsstand unklar ist")
            return
        still_open = {r["instId"] for r in left}
        try:
            # only cancel stops of contracts that are flat now; an open position keeps its stop
            algos = [a for a in get("/api/v5/trade/orders-algo-pending", credentials, ordType="conditional")
                     if coin_of(a.get("instId", "")) and a["instId"] not in still_open]
            for i in range(0, len(algos), 10):
                post("/api/v5/trade/cancel-algos", credentials,
                     [{"algoId": a["algoId"], "instId": a["instId"]} for a in algos[i:i + 10]])
            report["notes"].append(f"{len(algos)} verwaiste Stop-Order(s) storniert, Stops offener Positionen bleiben")
        except (PreflightError, OSError, KeyError) as e:
            report["errors"].append(f"Stop-Orders stornieren: {type(e).__name__}: {e}")
        return

    inst = instruments(credentials, report["notes"])
    report["instruments"] = {c: r["instId"] for c, r in inst.items()}
    missing = [c for c in COINS if c not in inst]
    if missing:
        report["notes"].append("keine X-Perp im Demo-Konto: " + ", ".join(missing))
    by_coin = {}
    for r in positions:
        by_coin.setdefault(coin_of(r["instId"]), []).append(r)
    own_margin = sum(Decimal(r.get("imr") or r.get("margin") or "0") for r in positions)

    for coin in COINS:
        try:
            sig = signal(closed_daily(credentials, coin))
            if not sig:
                report["notes"].append(f"{coin}: zu wenige geschlossene Tageskerzen")
                continue
            held = by_coin.get(coin, [])
            exited = False
            for r in held:  # exits also cover positions in older or non-selected contracts
                size = Decimal(r["pos"])
                if size > 0 and sig["exitLong"] or size < 0 and sig["exitShort"]:
                    close("exit", coin, r, "X")
                    exited = True
            if held or exited or coin not in inst or not (sig["long"] or sig["short"]):
                continue
            row = inst[coin]
            iid = row["instId"]
            ct_val, lot, min_sz = Decimal(row["ctVal"]), Decimal(row["lotSz"]), Decimal(row["minSz"])
            tick = Decimal(row.get("tickSz") or "0.00001")
            cid = f"{TAG}{coin}{day}E"
            history = get("/api/v5/trade/orders-history", credentials, instType="FUTURES", instId=iid, limit="100")
            if any(o.get("clOrdId") == cid for o in history):
                report["notes"].append(f"{coin}: heute bereits eingestiegen, kein zweiter Einstieg")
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
                                "ordType": "market", "sz": str(contracts), "clOrdId": cid,
                                "attachAlgoOrds": [{"slTriggerPx": str(round_down(stop, tick)),
                                                    "slOrdPx": "-1", "slTriggerPxType": "index"}]})
            report["notes"].append(f"{coin}: Signal {'Long' if side > 0 else 'Short'} am {sig['day']}, "
                                   f"Schluss {sig['close']}, Stop {stop.quantize(Decimal('0.0001'))}")
        except (PreflightError, OSError) as error:
            report["errors"].append(f"{coin}: {type(error).__name__}: {error}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "okx-demo-d2.json")
