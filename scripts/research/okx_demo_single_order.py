"""Reconcile and, if necessary, cancel the existing single demo order."""
import json
import os
import time
from decimal import Decimal

from okx_demo_preflight import INSTRUMENT, NAMES, PreflightError, get, request

CLIENT_ID = "MeridianBTCdemo20261128A"
SIZE = "0.0001"
ORDER = "/api/v5/trade/order"
IDENTITY = {"instId": INSTRUMENT, "clOrdId": CLIENT_ID}


def post(path, data, credentials, expires=None):
    rows = request("POST", path, credentials, json.dumps(data, separators=(",", ":")), expires)
    if len(rows) != 1 or rows[0]["sCode"] != "0" or rows[0]["clOrdId"] != CLIENT_ID:
        raise PreflightError("order acknowledgement missing or unmatched")
    return rows[0]["ordId"]


def cancel_and_check(credentials):
    for attempt in range(8):
        try:
            row, = get(ORDER, credentials, **IDENTITY)
            if (row["clOrdId"] != CLIENT_ID or row["instId"] != INSTRUMENT or
                    row["side"] != "buy" or Decimal(row["sz"]) != Decimal(SIZE)):
                raise PreflightError("order identity mismatch")
            print(f"Demo order {row['ordId']}: state={row['state']}, limit={row['px']}, "
                  f"filled={row['accFillSz']}", flush=True)
            if row["state"] in ("canceled", "filled"):
                return row
            if row["state"] in ("live", "partially_filled"):
                post("/api/v5/trade/cancel-order", IDENTITY, credentials)
        except (PreflightError, OSError, ValueError) as exc:
            print(f"Reconciliation attempt {attempt + 1}: {exc}", flush=True)
        time.sleep(1)
    raise PreflightError("terminal order state unconfirmed; reconcile the same client ID")


def run(credentials):
    final = cancel_and_check(credentials)
    positions = get("/api/v5/account/positions", credentials, instId=INSTRUMENT)
    pending = get("/api/v5/trade/orders-pending", credentials, instId=INSTRUMENT)
    balances, = get("/api/v5/account/balance", credentials, ccy="USDC")
    print("Final demo available USDC:", [row["availBal"] for row in balances["details"] if row["ccy"] == "USDC"])
    exposure = [row["pos"] for row in positions if Decimal(row["pos"]) != 0]
    print(f"Final demo positions={exposure}, pending standard orders={len(pending)}")
    if final["state"] != "canceled" or Decimal(final["accFillSz"]) or exposure or pending:
        raise PreflightError("demo rehearsal did not end unfilled, canceled and flat")


if __name__ == "__main__":
    credentials = tuple(os.environ[name] for name in NAMES)
    if not all(credentials):
        raise SystemExit("demo credentials missing")
    run(credentials)
