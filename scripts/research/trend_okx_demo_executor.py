"""Slow BTC/ETH trend (#1504) on a separate OKX EEA *demo* sub-account. Paper only.

Rules: research/OKX-XPERP-V1-STEP2-PREREGISTRATION.md, part A.
- Demo endpoint only: okx_demo_preflight.request pins eea.okx.com and x-simulated-trading: 1.
- Own sub-account, pinned by OKX_TREND_DEMO_UID. Withdrawal keys and unknown positions are refused.
- Signal from 60 closed Binance spot days. Missing data: no order at all.
- Model ledger: 500 USD per coin, 0.5x notional at entry, real fills, fees and funding from OKX.
- 30 % below the ledger's peak: close everything and stay stopped.
Modes: dry (default, sends nothing; without key only the signal), live, watch (no entries), kill.
Usage: trend_okx_demo_executor.py STATE_IN STATE_OUT. Pass "new" as STATE_IN for the first start only.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone
from decimal import ROUND_DOWN, Decimal as D
from urllib.request import Request, urlopen

from okx_demo_preflight import PreflightError, VenueError, get, request

NAMES = ("OKX_TREND_DEMO_API_KEY", "OKX_TREND_DEMO_SECRET_KEY", "OKX_TREND_DEMO_PASSPHRASE")
COINS = ("BTC", "ETH")
START, LEVERAGE, MAX_DRAWDOWN = D(500), D("0.5"), D("0.30")
TAG, DAY = "MTR", 86_400_000
ORDER = "/api/v5/trade/order"
CASH = {"USD", "USDC"}


class Halt(Exception):
    """Ledger and exchange disagree. Nothing may be traded until a person has looked."""


ERRORS = (PreflightError, Halt, OSError, KeyError, IndexError, ValueError, ArithmeticError)


def now_ms():
    return int(time.time() * 1000)


def signal(closes):
    if len(closes) != 60:
        raise PreflightError("signal needs 60 closed days")
    now, old, last = sum(closes[10:]) / 50, sum(closes[:50]) / 50, closes[-1]
    return 1 if last > now > old else -1 if last < now < old else 0


def daily_closes(rows, now):
    """Exactly the 60 consecutive UTC days that ended before today."""
    today = now // DAY * DAY
    closes = {int(r[0]): D(str(r[4])) for r in rows if int(r[0]) < today}
    days = [today - (60 - i) * DAY for i in range(60)]
    if any(d not in closes or not closes[d].is_finite() or closes[d] <= 0 for d in days):
        raise PreflightError("daily candles incomplete")
    return [closes[d] for d in days]


def read_signal(coin, now):
    url = f"https://data-api.binance.vision/api/v3/klines?symbol={coin}USDT&interval=1d&limit=62"
    with urlopen(Request(url, headers={"User-Agent": "Meridian-demo/1"}), timeout=15) as reply:
        return signal(daily_closes(json.load(reply), now))


def new_state(now):
    return {"id": "MERIDIAN-TREND-OKX-DEMO", "version": 1, "startedMs": now, "stopped": None,
            "peak": str(2 * START), "orders": [], "bills": [], "trades": [],
            "coins": {c: {"cash": str(START), "contracts": "0", "entry": "0", "instId": None,
                          "ctVal": "0"} for c in COINS}}


def coin_of(inst_id):
    return next((c for c in COINS if inst_id.startswith(c + "-USD_UM_XPERP-")), None)


# ---------- ledger ----------

def apply_fill(state, order, ct_val):
    coin = coin_of(order["instId"])
    book = state["coins"][coin]
    size, price = D(order["accFillSz"]), D(order["avgPx"])
    fee = D(order["fee"] or "0")
    if fee and order["feeCcy"] not in CASH:
        raise Halt(f"{coin}: unexpected fee currency")
    signed = size if order["side"] == "buy" else -size
    held, cash, stamp = D(book["contracts"]), D(book["cash"]), int(order["uTime"])
    if held and book["instId"] != order["instId"]:
        raise Halt(f"{coin}: fill in another contract")
    if held == 0:
        book.update(instId=order["instId"], ctVal=str(ct_val), entry=str(price), contracts=str(signed))
        state["trades"].append({"coin": coin, "side": 1 if signed > 0 else -1, "entryAt": stamp,
                                "entry": str(price), "contracts": str(size), "cashBefore": str(cash)})
    elif held * signed > 0:
        entry = (abs(held) * D(book["entry"]) + size * price) / (abs(held) + size)
        book.update(entry=str(entry), contracts=str(held + signed))
    else:
        if size > abs(held):
            raise Halt(f"{coin}: fill closes more than the ledger holds")
        cash += -signed * D(book["ctVal"]) * (price - D(book["entry"]))
        book["contracts"] = str(held + signed)
    cash += fee
    book["cash"] = str(cash)
    if held and D(book["contracts"]) == 0:
        trade = next(t for t in reversed(state["trades"]) if t["coin"] == coin and "exitAt" not in t)
        trade.update(exitAt=stamp, exit=str(price), net=str(cash - D(trade["cashBefore"])))
        book.update(contracts="0", entry="0", instId=None, ctVal="0")
    state["orders"].append(order["ordId"])


def ingest(state, keys):
    """Replay own fills and funding that the ledger does not contain yet, in time order."""
    events, seen = {}, set(state["orders"])
    begin = str(max(state["startedMs"] - 60_000, int(state.get("syncedMs", 0)) - 7 * DAY))
    for path in ("/api/v5/trade/orders-history", "/api/v5/trade/orders-history-archive"):
        after = {}
        for _ in range(50):
            rows = get(path, keys, instType="FUTURES", begin=begin, limit="100", **after)
            for r in rows:
                if (r["clOrdId"].startswith(TAG) and r["ordId"] not in seen and D(r["accFillSz"] or "0") > 0
                        and r["state"] in ("filled", "canceled", "mmp_canceled")):
                    events["o" + r["ordId"]] = (int(r["uTime"]), 1, r)
            if len(rows) < 100:
                break
            after = {"after": rows[-1]["ordId"]}
        else:
            raise Halt("order history too long")
    known, after = set(state["bills"]), {}
    begin = str(max(state["startedMs"], int(state.get("billsMs", state["startedMs"])) - 2 * DAY))
    for _ in range(50):
        rows = get("/api/v5/account/bills-archive", keys, instType="FUTURES", type="8", begin=begin,
                   limit="100", **after)
        for r in rows:
            if coin_of(r["instId"]) and r["billId"] not in known:
                events["b" + r["billId"]] = (int(r["ts"]), 0, r)
        if len(rows) < 100:
            break
        after = {"after": rows[-1]["billId"]}
    else:
        raise Halt("funding history too long")
    values = {}
    for stamp, kind, row in sorted(events.values(), key=lambda e: e[:2]):
        if kind:
            if row["instId"] not in values:
                values[row["instId"]] = contract_value(keys, row["instId"])
            apply_fill(state, row, values[row["instId"]])
        else:
            if row["ccy"] not in CASH:
                raise Halt("unexpected funding currency")
            book = state["coins"][coin_of(row["instId"])]
            book["cash"] = str(D(book["cash"]) + D(row["balChg"]))
            state["bills"] = (state["bills"] + [row["billId"]])[-300:]
            state["billsMs"] = max(stamp, int(state.get("billsMs", 0)))
    state["syncedMs"] = now_ms()


def settle(state, keys, order):
    """Book our own fill at once; order history and positions may appear a few seconds later."""
    if order["ordId"] not in state["orders"]:
        apply_fill(state, order, contract_value(keys, order["instId"]))
    for left in range(9, -1, -1):
        try:
            return reconcile(state, keys)
        except Halt:
            if not left:
                raise
            time.sleep(1)


def reconcile(state, keys):
    """Every open position on the account must be exactly the ledger's position."""
    held = {}
    for r in get("/api/v5/account/positions", keys):
        if D(r.get("pos") or "0") != 0:
            held[r["instId"]] = D(r["pos"])
    book = {b["instId"]: D(b["contracts"]) for b in state["coins"].values() if D(b["contracts"]) != 0}
    if held != book:
        raise Halt("positions on the exchange differ from the ledger")


def mark(state, keys):
    total = D(0)
    for book in state["coins"].values():
        value = D(book["cash"])
        if D(book["contracts"]) != 0:
            px = D(get("/api/v5/public/mark-price", keys, instType="FUTURES", instId=book["instId"])[0]["markPx"])
            value += D(book["contracts"]) * D(book["ctVal"]) * (px - D(book["entry"]))
        total += value
    return total


# ---------- exchange ----------

def usable(row, coin):
    return (coin_of(row["instId"]) == coin and row.get("state") == "live" and row.get("ctType") == "linear"
            and row.get("settleCcy") in CASH and row.get("ctValCcy") == coin)


def contract(keys, coin):
    rows = [r for r in get("/api/v5/account/instruments", keys, instType="FUTURES") if usable(r, coin)]
    if not rows:
        raise PreflightError(f"{coin}: no live X-Perp")
    return max(rows, key=lambda r: int(r["expTime"]))


def contract_value(keys, inst_id):
    row, = get("/api/v5/account/instruments", keys, instType="FUTURES", instId=inst_id)
    if row["ctValCcy"] != coin_of(inst_id):
        raise Halt("contract specification changed")
    return D(row["ctVal"])


def find_order(keys, inst_id, cid):
    try:
        rows = get(ORDER, keys, instId=inst_id, clOrdId=cid)
    except VenueError as error:
        if error.code in ("51603", "51001"):
            return None
        raise
    return rows[0] if rows else None


def send(keys, body):
    """One market order. An unclear answer is resolved by looking the order up, never by a second order."""
    if find_order(keys, body["instId"], body["clOrdId"]) is None:
        try:
            request("POST", ORDER, keys, json.dumps(body, separators=(",", ":")), expires=now_ms() + 10_000)
        except VenueError:
            raise
        except (PreflightError, OSError):
            pass
    for _ in range(12):
        row = find_order(keys, body["instId"], body["clOrdId"])
        if row and row["state"] in ("filled", "canceled", "mmp_canceled"):
            if row["state"] != "filled":
                raise PreflightError("market order not completely filled")
            return row
        time.sleep(1)
    raise Halt("order state unclear, check the account")


def close_body(inst_id, contracts, cid, mode="cross"):
    return {"instId": inst_id, "tdMode": mode, "side": "sell" if contracts > 0 else "buy", "ordType": "market",
            "sz": str(abs(contracts)), "reduceOnly": True, "clOrdId": cid}


def round_down(value, step):
    return (value / step).to_integral_value(rounding=ROUND_DOWN) * step


def account_check(keys):
    cfg = get("/api/v5/account/config", keys)[0]
    expected = os.environ.get("OKX_TREND_DEMO_UID", "")
    if not expected or cfg.get("uid") != expected:
        raise PreflightError("key does not belong to the configured trend sub-account")
    perms = set(cfg["perm"].split(","))
    if "trade" not in perms or "withdraw" in perms:
        raise PreflightError("demo key must have trade permission and no withdraw permission")
    if cfg.get("posMode") != "net_mode":
        raise PreflightError("expects net position mode")
    if cfg["uid"] == cfg["mainUid"]:
        raise PreflightError("expects a demo sub-account, not the main demo account")


def close_all(state, keys, label, report):
    """Each coin on its own: a failed close must not keep the other position open."""
    stamp = datetime.now(timezone.utc).strftime("%y%m%d%H%M")
    for coin, book in state["coins"].items():
        if D(book["contracts"]) != 0:
            try:
                settle(state, keys, send(keys, close_body(book["instId"], D(book["contracts"]),
                                                          f"{TAG}{coin}{stamp}{label}")))
            except ERRORS as error:
                report["errors"].append(f"{coin}: {type(error).__name__}: {error}")


def kill(state, keys, report):
    """Close every BTC/ETH X-Perp on this account, even if the ledger is damaged."""
    state["stopped"] = state["stopped"] or {"at": now_ms(), "reason": "Not-Aus"}
    stamp = datetime.now(timezone.utc).strftime("%y%m%d%H%M")
    for r in get("/api/v5/account/positions", keys, instType="FUTURES"):
        coin = coin_of(r["instId"])
        if coin and D(r.get("pos") or "0") != 0:
            try:
                send(keys, close_body(r["instId"], D(r["pos"]), f"{TAG}{coin}{stamp}K", r.get("mgnMode", "cross")))
                report["notes"].append(f"{coin}: geschlossen")
            except ERRORS as error:
                report["errors"].append(f"{coin}: {type(error).__name__}: {error}")
    left = [r["instId"] for r in get("/api/v5/account/positions", keys) if D(r.get("pos") or "0") != 0]
    if left:
        report["errors"].append(f"Not-Aus unvollständig: {len(left)} Position(en) offen")
    ingest(state, keys)


# ---------- decision ----------

def trade(state, keys, targets, day, dry, report):
    for coin in COINS:
        try:
            trade_coin(coin, state, keys, targets, day, dry, report)
        except Halt:
            raise
        except ERRORS as error:
            report["errors"].append(f"{coin}: {type(error).__name__}: {error}")


def trade_coin(coin, state, keys, targets, day, dry, report):
    book, target = state["coins"][coin], targets[coin]
    held = D(book["contracts"])
    side = 1 if held > 0 else -1 if held < 0 else 0
    if side == target:
        return
    if held:
        report["actions"].append({"coin": coin, "kind": "exit", "sent": not dry})
        if not dry:
            settle(state, keys, send(keys, close_body(book["instId"], held, f"{TAG}{coin}{day}X")))
    if not target:
        return
    row = contract(keys, coin)
    px = D(get("/api/v5/public/mark-price", keys, instType="FUTURES", instId=row["instId"])[0]["markPx"])
    cash = D(state["coins"][coin]["cash"])
    size = round_down(LEVERAGE * cash / px / D(row["ctVal"]), D(row["lotSz"])) if cash > 0 else D(0)
    if size < D(row["minSz"]):
        report["notes"].append(f"{coin}: Größe unter Mindestmenge")
        return
    report["actions"].append({"coin": coin, "kind": "entry", "side": target, "contracts": str(size),
                              "sent": not dry})
    if not dry:
        settle(state, keys, send(keys, {
            "instId": row["instId"], "tdMode": "cross", "side": "buy" if target > 0 else "sell",
            "ordType": "market", "sz": str(size), "clOrdId": f"{TAG}{coin}{day}E"}))


def run(mode, state, keys, report, now):
    targets = None
    if mode in ("dry", "live") and not state["stopped"]:
        targets = {c: read_signal(c, now) for c in COINS}   # both or nothing
        report["signals"] = targets
    if not all(keys):
        if mode != "dry":
            raise PreflightError("trend demo key missing")
        report["notes"].append("Kein Trend-Demo-Key: nur Signal geprüft")
        return
    account_check(keys)
    if mode == "kill":
        kill(state, keys, report)
        return
    ingest(state, keys)
    reconcile(state, keys)
    total = mark(state, keys)
    peak = max(D(state["peak"]), total)
    state["peak"] = str(peak)
    if not state["stopped"] and total <= peak * (1 - MAX_DRAWDOWN):
        report["notes"].append("Verlustgrenze 30 % erreicht")
        if mode != "dry":
            state["stopped"] = {"at": now, "reason": "Rückgang 30 %"}
    if state["stopped"]:
        if mode != "dry":
            close_all(state, keys, "S", report)
    elif targets and total > peak * (1 - MAX_DRAWDOWN):
        trade(state, keys, targets, datetime.fromtimestamp(now / 1000, timezone.utc).strftime("%y%m%d"),
              mode == "dry", report)
    total = mark(state, keys)
    state["peak"] = str(max(D(state["peak"]), total))
    report.update(equityUsd=str(total), netUsd=str(total - 2 * START),
                  drawdownPct=str(100 * (1 - total / D(state["peak"]))))


def main(source, out):
    mode = os.environ.get("MODE", "dry")
    if mode not in ("dry", "live", "watch", "kill"):
        sys.exit("MODE must be dry, live, watch or kill")
    now = now_ms()
    if source == "new":
        state = new_state(now)
    else:
        with open(source) as f:
            state = json.load(f)
        if state.get("id") != "MERIDIAN-TREND-OKX-DEMO" or state.get("version") != 1:
            sys.exit("unknown state file")
    report = {"mode": mode, "asOf": datetime.fromtimestamp(now / 1000, timezone.utc).isoformat(timespec="seconds"),
              "actions": [], "notes": [], "errors": []}
    try:
        run(mode, state, tuple(os.environ.get(n, "") for n in NAMES), report, now)
    except ERRORS as error:
        report["errors"].append(f"{type(error).__name__}: {error}")
    state["report"] = report
    with open(out, "w") as f:
        json.dump(state, f, indent=1, sort_keys=True)
    print(json.dumps(report, indent=1, ensure_ascii=False))
    if report["errors"]:
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
