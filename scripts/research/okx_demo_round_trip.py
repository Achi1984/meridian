"""Reconcile a one-shot, minimum-size BTC X-Perp demo round trip."""
import json
import os
import time
from decimal import Decimal

from okx_demo_preflight import INSTRUMENT, NAMES, PreflightError, VenueError, check, get, request

SIZE = Decimal("0.0001")
ENTRY = "MeridianDemoRT20261128Buy"
EXIT = "MeridianDemoRT20261128Sell"
ORDER = "/api/v5/trade/order"


def lookup(keys, client_id, side=None):
    try:
        row, = get(ORDER, keys, instId=INSTRUMENT, clOrdId=client_id)
    except VenueError as exc:
        if exc.code == "51603":
            return None
        raise
    side = side or ("buy" if client_id == ENTRY else "sell")
    if (row["instId"] != INSTRUMENT or row["clOrdId"] != client_id or row["side"] != side
            or Decimal(row["sz"]) != SIZE or (side == "sell" and str(row["reduceOnly"]).lower() != "true")):
        raise PreflightError("order identity mismatch")
    return row


def await_terminal(keys, client_id, side):
    for _ in range(10):
        row = lookup(keys, client_id, side)
        if row and row["state"] in ("filled", "canceled"):
            return row
        time.sleep(1)
    raise PreflightError(f"unresolved order {client_id}; use reconciliation")


def submit(keys, client_id, **fields):
    if fields.get("reduceOnly") is not True or fields.get("side") != "sell":
        raise PreflightError("archived round trip only accepts reduce-only exits")
    data = dict(instId=INSTRUMENT, clOrdId=client_id, sz=str(SIZE), tdMode="cross", **fields)
    try:
        ack, = request("POST", ORDER, keys, json.dumps(data, separators=(",", ":")),
                       int(time.time() * 1000) + 5000)
        if ack.get("sCode") != "0" or ack.get("clOrdId") != client_id:
            raise PreflightError("unmatched acknowledgement")
    except (OSError, PreflightError, ValueError) as exc:
        print(f"Placement response for {client_id}: {exc}", flush=True)
    return await_terminal(keys, client_id, fields["side"])


def position(keys):
    rows = get("/api/v5/account/positions", keys, instId=INSTRUMENT)
    nonzero = [row for row in rows if Decimal(row["pos"]) != 0]
    if not nonzero:
        return Decimal(0)
    row, = nonzero
    if row["instId"] != INSTRUMENT or row["posSide"] != "net" or row["mgnMode"] != "cross":
        raise PreflightError("unexpected demo position")
    return Decimal(row["pos"])


def verify_position(keys, expected):
    for _ in range(8):
        actual = position(keys)
        if actual == expected:
            print(f"Verified demo position: {actual} BTC", flush=True)
            return
        time.sleep(1)
    raise PreflightError(f"position mismatch, expected {expected}, observed {actual}")


def run(keys, entry_id=ENTRY, exit_id=EXIT):
    entry = lookup(keys, entry_id, "buy")
    close = lookup(keys, exit_id, "sell")
    if entry is None:
        raise PreflightError("archived pilot has no recoverable entry")
    elif entry["state"] not in ("filled", "canceled"):
        entry = await_terminal(keys, entry_id, "buy")
    if Decimal(entry["accFillSz"]) != SIZE:
        verify_position(keys, Decimal(entry["accFillSz"]))
        raise PreflightError("minimum-size demo entry did not fully fill")
    if close is None:
        verify_position(keys, SIZE)
        if get("/api/v5/trade/orders-pending", keys, instId=INSTRUMENT):
            raise PreflightError("unexpected open order")
        close = submit(keys, exit_id, side="sell", ordType="market", reduceOnly=True)
    elif close["state"] not in ("filled", "canceled"):
        close = await_terminal(keys, exit_id, "sell")
    if Decimal(close["accFillSz"]) != SIZE:
        raise PreflightError("demo exit did not fully fill")
    verify_position(keys, Decimal(0))
    check(keys)
    if any(row["feeCcy"] != "USDC" for row in (entry, close)):
        raise PreflightError("unexpected fee currency")
    fees = sum(Decimal(row["fee"]) for row in (entry, close))
    gross = Decimal(close["pnl"])
    modeled = SIZE * (Decimal(close["avgPx"]) - Decimal(entry["avgPx"]))
    print(f"Entry {entry['ordId']}: {entry['avgPx']} USD, fee {entry['fee']} USDC")
    print(f"Exit {close['ordId']}: {close['avgPx']} USD, fee {close['fee']} USDC")
    print(f"OKX gross {gross}; calculated gross {modeled}; net after fees {gross + fees} USDC")
    if abs(modeled - gross) > Decimal("0.00000001"):
        raise PreflightError("realized trading PnL mismatch")

    return gross, fees


if __name__ == "__main__":
    keys = tuple(os.environ[name] for name in NAMES)
    run(keys)
