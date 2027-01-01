"""Synthetic-only, offline paired-net reference; not an execution or evidence gate.

The caller supplies the complete opportunity universe and one decision per arm
and opportunity. Times are UTC and before 2027. Monetary inputs are finite
Decimals in one common unit: gross PnL, total fees, total slippage, and signed
funding cost (negative means a credit). An executed trade has one realized
close time; SKIP has no execution fields. MISSING is never scored.

The fixed sensitivity ranking uses base-cost BOS only: highest net executed
trades first, ties by opportunity ID; highest total net opportunity weeks
first, ties by ISO year/week. Drop up to five IDs or weeks from *all* arms.
Weeks are assigned by opportunity time, not close time. MaxDD is the largest
absolute decline in cumulative realized net from a zero starting equity, in
close-time order (ties by opportunity ID); it is not mark-to-market drawdown.
Empty subsets have zero totals and None means, not invented observations.

Run tests: python -m unittest discover -s research/pt-copilot-3137 -p 'test_*.py'
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal


ARMS = ("BOS", "Score", "Ablation")
ZERO = Decimal(0)
FIELDS = ("gross", "fees", "slippage", "funding", "close_time")


class IncompletePairing(ValueError):
    """No comparison is available for missing or ambiguous observations."""


@dataclass(frozen=True)
class Opportunity:
    id: str
    time: datetime
    valid: bool


@dataclass(frozen=True)
class Decision:
    opportunity_id: str
    action: str
    gross: Decimal | None = None
    fees: Decimal | None = None
    slippage: Decimal | None = None
    funding: Decimal | None = None
    close_time: datetime | None = None


def _utc_before_2027(value):
    return (
        isinstance(value, datetime)
        and value.tzinfo is not None
        and value.utcoffset() == timedelta(0)
        and value.year < 2027
    )


def _prepare(opportunities, decisions):
    universe = {}
    for opportunity in opportunities:
        if (
            not isinstance(opportunity, Opportunity)
            or not isinstance(opportunity.id, str)
            or not opportunity.id.strip()
            or opportunity.id != opportunity.id.strip()
            or opportunity.id in universe
            or opportunity.valid is not True
            or not _utc_before_2027(opportunity.time)
        ):
            raise IncompletePairing("invalid or duplicate opportunity")
        universe[opportunity.id] = opportunity
    if not universe or not isinstance(decisions, dict) or set(decisions) != set(ARMS):
        raise IncompletePairing("expected a nonempty universe and exactly three arms")

    paired = {}
    for arm in ARMS:
        rows = {}
        for row in decisions[arm]:
            if (
                not isinstance(row, Decision)
                or not isinstance(row.opportunity_id, str)
                or row.opportunity_id not in universe
                or row.opportunity_id in rows
            ):
                raise IncompletePairing(f"{arm}: unknown or duplicate opportunity")
            if row.action == "MISSING":
                raise IncompletePairing(f"{arm}/{row.opportunity_id}: execution missing, unscored")
            if row.action == "SKIP":
                if any(getattr(row, field) is not None for field in FIELDS):
                    raise IncompletePairing(f"{arm}/{row.opportunity_id}: ambiguous SKIP")
            elif row.action == "EXECUTED":
                amounts = (row.gross, row.fees, row.slippage, row.funding)
                if (
                    any(not isinstance(value, Decimal) or not value.is_finite() for value in amounts)
                    or row.fees < ZERO
                    or row.slippage < ZERO
                    or not _utc_before_2027(row.close_time)
                    or row.close_time < universe[row.opportunity_id].time
                ):
                    raise IncompletePairing(f"{arm}/{row.opportunity_id}: incomplete execution")
            else:
                raise IncompletePairing(f"{arm}/{row.opportunity_id}: unknown action")
            rows[row.opportunity_id] = row
        if set(rows) != set(universe):
            raise IncompletePairing(f"{arm}: incomplete opportunity set")
        paired[arm] = rows
    return universe, paired


def _net(row, cost_multiplier):
    if row.action == "SKIP":
        return ZERO
    return row.gross - cost_multiplier * (row.fees + row.slippage) - row.funding


def _week(opportunity):
    iso = opportunity.time.isocalendar()
    return (iso.year, iso.week)


def _summarize(ids, paired, cost_multiplier):
    values = {
        arm: {key: _net(paired[arm][key], cost_multiplier) for key in sorted(ids)}
        for arm in ARMS
    }
    arms = {}
    for arm in ARMS:
        trades = sorted(
            (paired[arm][key] for key in ids if paired[arm][key].action == "EXECUTED"),
            key=lambda row: (row.close_time, row.opportunity_id),
        )
        total = sum(values[arm].values(), ZERO)
        equity = peak = max_drawdown = ZERO
        for trade in trades:
            equity += values[arm][trade.opportunity_id]
            peak = max(peak, equity)
            max_drawdown = max(max_drawdown, peak - equity)
        arms[arm] = {
            "net": total,
            "opportunities": len(ids),
            "trades": len(trades),
            "per_opportunity": total / len(ids) if ids else None,
            "per_trade": total / len(trades) if trades else None,
            "max_drawdown": max_drawdown,
        }
    differences = {}
    for arm in ("Score", "Ablation"):
        by_id = {key: values[arm][key] - values["BOS"][key] for key in sorted(ids)}
        total = sum(by_id.values(), ZERO)
        differences[arm] = {
            "by_opportunity": by_id,
            "net": total,
            "per_opportunity": total / len(ids) if ids else None,
        }
    return {"arms": arms, "versus_bos": differences}


def compare(opportunities, decisions):
    """Return all fixed comparisons or raise IncompletePairing; never select a winner."""
    universe, paired = _prepare(opportunities, decisions)
    ids = set(universe)
    bos = paired["BOS"]
    trade_ids = sorted(
        (key for key in ids if bos[key].action == "EXECUTED"),
        key=lambda key: (-_net(bos[key], 1), key),
    )[:5]
    weeks = {_week(opportunity) for opportunity in universe.values()}
    week_net = {
        week: sum(
            (_net(bos[key], 1) for key in sorted(ids) if _week(universe[key]) == week),
            ZERO,
        )
        for week in weeks
    }
    omitted_weeks = sorted(weeks, key=lambda week: (-week_net[week], week))[:5]
    without_weeks = {key for key in ids if _week(universe[key]) not in omitted_weeks}
    return {
        "omitted_trade_opportunity_ids": trade_ids,
        "omitted_weeks": omitted_weeks,
        "base": _summarize(ids, paired, 1),
        "double_fees_slippage": _summarize(ids, paired, 2),
        "without_top_five_trades": _summarize(ids - set(trade_ids), paired, 1),
        "without_top_five_weeks": _summarize(without_weeks, paired, 1),
    }
