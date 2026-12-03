"""Attribute archived BTC scalp replay trades without rerunning the strategy."""
import argparse
import json
import math
from pathlib import Path

from compare_btc_scalp_timeouts import BAR_MS, FEE, IMPACT, NOTIONAL_USDT


INITIAL_BALANCE = 1000.0
TOLERANCE = 1e-8
TRADE_FIELDS = ("at", "entry", "side", "exitBar", "exit", "reason", "pnl")


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def timestamp(value):
    return type(value) is int and value >= 0


def close(a, b):
    return math.isclose(a, b, rel_tol=0, abs_tol=TOLERANCE)


def trade_attribution(trade, start, cursor):
    if not isinstance(trade, dict) or any(k not in trade for k in TRADE_FIELDS):
        raise ValueError("incomplete trade")
    at, exit_bar = trade["at"], trade["exitBar"]
    side, entry, exit_price, pnl = (trade[k] for k in ("side", "entry", "exit", "pnl"))
    if (not timestamp(at) or not timestamp(exit_bar) or at % BAR_MS or exit_bar % BAR_MS
            or at < start or exit_bar < at or exit_bar + BAR_MS > cursor
            or type(side) is not int or side not in (-1, 1)
            or not all(number(v) for v in (entry, exit_price, pnl))
            or entry <= 0 or exit_price <= 0 or trade["reason"] not in ("stop", "target", "timeout")
            or trade.get("entryTiming", "unknown") not in ("timely", "delayed", "unknown")):
        raise ValueError("invalid trade or timestamp")
    if "exitAt" in trade and (not timestamp(trade["exitAt"])
                              or not exit_bar <= trade["exitAt"] <= cursor):
        raise ValueError("invalid exitAt")
    quantity = NOTIONAL_USDT / entry
    raw_entry = entry / (1 + side * IMPACT)
    raw_exit = exit_price / (1 - side * IMPACT)
    gross = quantity * side * (raw_exit - raw_entry)
    impact = quantity * IMPACT * (raw_entry + raw_exit)
    fees = quantity * FEE * (entry + exit_price)
    if not all(map(math.isfinite, (gross, impact, fees))) or not close(gross - impact - fees, pnl):
        raise ValueError("trade does not reconcile to the fixed cost model")
    return {"gross_raw_move": gross, "impact_cost": impact, "fees": fees, "recorded_net": pnl}


def rollup(rows):
    names = ("gross_raw_move", "impact_cost", "fees", "recorded_net")
    totals = {name: math.fsum(row[name] for _, row in rows) for name in names}
    totals["reconciliation_residual"] = (totals["gross_raw_move"] - totals["impact_cost"]
                                         - totals["fees"] - totals["recorded_net"])
    return {"count": len(rows), "usdt": totals}


def analyze(snapshots):
    if not snapshots:
        raise ValueError("at least one snapshot is required")
    campaign = None
    previous_cursor = previous_asof = None
    histories = {}
    for snapshot in snapshots:
        if not isinstance(snapshot, dict):
            raise ValueError("snapshot must be an object")
        start, cursor, asof = (snapshot.get(k) for k in ("start", "cursor", "asOf"))
        if (not all(timestamp(v) for v in (start, cursor, asof))
                or start % BAR_MS or cursor % BAR_MS or start > cursor + BAR_MS or cursor > asof):
            raise ValueError("invalid campaign timestamps")
        if previous_cursor is not None and (cursor < previous_cursor or asof < previous_asof):
            raise ValueError("snapshots are not ordered")
        pair = snapshot.get("timeoutComparison")
        states = {"baseline": (snapshot, start)}
        if pair is not None:
            if (not isinstance(pair, dict) or not timestamp(pair.get("start"))
                    or pair["start"] % BAR_MS or pair["start"] > cursor
                    or not isinstance(pair.get("arms"), dict) or set(pair["arms"]) != {"10", "20"}):
                raise ValueError("invalid timeout comparison")
            states.update({f"timeout_{name}": (pair["arms"][name], pair["start"]) for name in ("10", "20")})
        identity = (start, snapshot.get("basis"), snapshot.get("config"),
                    None if pair is None else (pair["start"], pair.get("config")),
                    tuple((name, state.get("config") if isinstance(state, dict) else None)
                          for name, (state, _) in states.items()))
        if campaign is None:
            campaign = identity
        elif identity != campaign:
            raise ValueError("campaign or config changed")
        for name, (state, arm_start) in states.items():
            if not isinstance(state, dict) or not isinstance(state.get("trades"), list):
                raise ValueError(f"{name}: invalid state")
            closed, balance = state.get("closed"), state.get("balance")
            if type(closed) is not int or closed < 0 or not number(balance):
                raise ValueError(f"{name}: invalid balance or closed count")
            history = histories.setdefault(name, {"trades": {}, "closed": None, "balance": None})
            local = {}
            for trade in state["trades"]:
                amounts = trade_attribution(trade, arm_start, cursor)
                at = trade["at"]
                if at in local:
                    raise ValueError(f"{name}: duplicate trade in snapshot")
                # Peak is a separately measured mark annotation, not a fill.
                canonical = {k: v for k, v in trade.items() if k != "peak"}
                local[at] = (canonical, amounts)
                if at in history["trades"] and history["trades"][at][0] != canonical:
                    raise ValueError(f"{name}: conflicting trade copies")
            ordered = sorted(local.values(), key=lambda row: row[0]["at"])
            if any(a[0]["exitBar"] >= b[0]["at"] for a, b in zip(ordered, ordered[1:])):
                raise ValueError(f"{name}: overlapping trades")
            if len(local) > closed:
                raise ValueError(f"{name}: closed count smaller than journal")
            position = state.get("position")
            if position is not None:
                if (not isinstance(position, dict) or not timestamp(position.get("at"))
                        or position["at"] % BAR_MS or not arm_start <= position["at"] < cursor
                        or type(position.get("side")) is not int or position["side"] not in (-1, 1)
                        or not number(position.get("entry")) or position["entry"] <= 0
                        or (ordered and ordered[-1][0]["exitBar"] >= position["at"])):
                    raise ValueError(f"{name}: invalid open position")
            new = {at: row for at, row in local.items() if at not in history["trades"]}
            if history["closed"] is not None:
                prior_position = history["position"]
                if prior_position is not None:
                    prior_key = tuple(prior_position[k] for k in ("at", "entry", "side"))
                    current_key = (tuple(position[k] for k in ("at", "entry", "side"))
                                   if position is not None else None)
                    closed_position = local.get(prior_position["at"])
                    closed_key = (tuple(closed_position[0][k] for k in ("at", "entry", "side"))
                                  if closed_position is not None else None)
                    if prior_key != current_key and prior_key != closed_key:
                        raise ValueError(f"{name}: prior open position is missing or changed")
                if (closed - history["closed"] != len(new)
                        or any(row[0]["exitBar"] < previous_cursor for row in new.values())
                        or not close(balance - history["balance"],
                                     math.fsum(row[1]["recorded_net"] for row in new.values()))):
                    raise ValueError(f"{name}: incomplete balance reconciliation between snapshots")
            history["trades"].update(new)
            recovered = sorted(history["trades"].values(), key=lambda row: row[0]["at"])
            if any(a[0]["exitBar"] >= b[0]["at"] for a, b in zip(recovered, recovered[1:])):
                raise ValueError(f"{name}: overlapping recovered trades")
            if len(history["trades"]) > closed:
                raise ValueError(f"{name}: recovered count exceeds closed count")
            if len(history["trades"]) == closed and not close(
                    balance - INITIAL_BALANCE,
                    math.fsum(row[1]["recorded_net"] for row in history["trades"].values())):
                raise ValueError(f"{name}: lifetime balance does not reconcile")
            history["closed"], history["balance"] = closed, balance
            history["position"] = position
        previous_cursor, previous_asof = cursor, asof

    results = {}
    for name, history in histories.items():
        rows = [history["trades"][at] for at in sorted(history["trades"])]
        missing = history["closed"] - len(rows)
        groups = {}
        for field in ("reason", "side"):
            keys = ("stop", "target", "timeout") if field == "reason" else (-1, 1)
            groups[field] = {str(key): rollup([row for row in rows if row[0][field] == key]) for key in keys}
        results[name] = {
            "scope": "fully_recovered_lifetime" if missing == 0 else "retained_sample",
            "closed_count": history["closed"], "recovered_count": len(rows), "missing_count": missing,
            "balance_usdt": history["balance"],
            "unexplained_lifetime_net_usdt": (history["balance"] - INITIAL_BALANCE
                                             - math.fsum(row[1]["recorded_net"] for row in rows)),
            "lifetime_balance_reconciled": missing == 0,
            "total": rollup(rows), "by_exit_reason": groups["reason"], "by_side": groups["side"],
            "by_entry_timing": {
                timing: rollup([row for row in rows
                                if row[0].get("entryTiming", "unknown") == timing])
                for timing in ("timely", "delayed", "unknown")
            },
        }
    return {
        "basis": "Minute replay fills; recorded net before funding. Not forward quote execution evidence.",
        "quantity": "100 USDT / modeled entry, fixed on the original trigger path",
        "campaign_start": campaign[0], "last_cursor": previous_cursor, "snapshot_count": len(snapshots),
        "arms": results,
    }


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshots", nargs="+", type=Path, help="ordered local btc-scalp-paper JSON snapshots")
    args = parser.parse_args(argv)
    try:
        snapshots = []
        for path in args.snapshots:
            with path.open(encoding="utf-8") as source:
                snapshots.append(json.load(source, object_pairs_hook=unique_object,
                                           parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f"invalid JSON number: {value}"))))
        result = analyze(snapshots)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
