import math
from collections.abc import Mapping


_BEST_CLOSURES_TO_OMIT = 3
_NUMERIC_FIELDS = ("gross_pnl", "fees", "slippage", "funding_pnl")


def leave_best_three_after_cost_stress(trades):
    seen_ids = set()
    scored = []

    for trade in trades:
        if not isinstance(trade, Mapping):
            raise ValueError("each trade must be a mapping")

        trade_id = trade.get("trade_id")
        if not isinstance(trade_id, str) or not trade_id.strip():
            raise ValueError("trade_id must be a non-empty string")
        if trade_id in seen_ids:
            raise ValueError(f"duplicate trade_id: {trade_id}")
        seen_ids.add(trade_id)

        values = {}
        for field in _NUMERIC_FIELDS:
            value = trade.get(field)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{field} must be a finite number")
            try:
                finite = math.isfinite(value)
            except OverflowError:
                finite = False
            if not finite:
                raise ValueError(f"{field} must be a finite number")
            if field in ("fees", "slippage") and value < 0:
                raise ValueError(f"{field} must not be negative")
            values[field] = value

        scored.append({
            "trade_id": trade_id,
            "net_pnl": (
                values["gross_pnl"] - values["fees"] - values["slippage"]
                + values["funding_pnl"]
            ),
            "stressed_net_pnl": (
                values["gross_pnl"] - 2 * values["fees"] - 2 * values["slippage"]
                + values["funding_pnl"]
            ),
            "funding_pnl": values["funding_pnl"],
        })

    ranked = sorted(scored, key=lambda row: (-row["stressed_net_pnl"], row["trade_id"]))
    excluded_ids = tuple(
        row["trade_id"] for row in ranked[:_BEST_CLOSURES_TO_OMIT]
    )
    excluded = set(excluded_ids)

    return {
        "ranked": tuple(
            {**row, "omitted": row["trade_id"] in excluded}
            for row in ranked
        ),
        "excluded_ids": excluded_ids,
        "retained_ids": tuple(
            row["trade_id"] for row in ranked if row["trade_id"] not in excluded
        ),
    }
