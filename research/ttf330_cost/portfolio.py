"""Offline reference for weekly long-only portfolio rebalancing.

Inputs are monetary position values, simple weekly strategy returns and target
weights of post-fee equity. Rates are fractions (7 bp = 0.0007); strategy
returns may already include strategy-level costs. This model adds only the
specified portfolio turnover fee. Cash earns zero. Each week rebalances before
applying its returns, and the final holdings are sold once at the same rate.
There are no timestamps, orders, market data, slippage or execution model.
"""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Rebalance:
    positions: tuple[float, ...]
    cash: float
    equity: float
    turnover: float
    fee: float


@dataclass(frozen=True)
class Week:
    rebalance: Rebalance
    end_positions: tuple[float, ...]
    end_equity: float


@dataclass(frozen=True)
class Result:
    weeks: tuple[Week, ...]
    terminal_turnover: float
    terminal_fee: float
    final_cash: float


def _number(value, name):
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return value


def _nonnegative(value, name):
    value = _number(value, name)
    if value < 0:
        raise ValueError(f"{name} must be nonnegative")
    return value


def _rate(value):
    value = _nonnegative(value, "fee_rate")
    if value >= 1:
        raise ValueError("fee_rate must be less than 1")
    return value


def _sum(values):
    try:
        result = math.fsum(values)
    except OverflowError as exc:
        raise ValueError("portfolio value exceeds finite range") from exc
    if not math.isfinite(result):
        raise ValueError("portfolio value exceeds finite range")
    return result


def rebalance(positions, cash, weights, fee_rate):
    """Rebalance drifted positions to weights of equity remaining after fees."""
    positions = tuple(_nonnegative(x, "position") for x in positions)
    cash = _nonnegative(cash, "cash")
    weights = tuple(_nonnegative(x, "weight") for x in weights)
    fee_rate = _rate(fee_rate)
    if len(positions) != len(weights):
        raise ValueError("positions and weights must have equal length")
    weight_sum = _sum(weights)
    if weight_sum > 1:
        raise ValueError("weights must sum to at most 1")
    equity_before = _sum((*positions, cash))
    if equity_before == 0:
        return Rebalance(positions, 0.0, 0.0, 0.0, 0.0)

    # Solve q + fee_rate * sum(|weight_i*q - position_i/equity|) = 1.
    # Its left side is strictly increasing for fee_rate < 1 and sum(weights) <= 1.
    fractions = tuple(position / equity_before for position in positions)
    low, high = 0.0, 1.0
    for _ in range(100):
        q = (low + high) / 2
        turnover_fraction = _sum(abs(w * q - p) for w, p in zip(weights, fractions))
        if q + fee_rate * turnover_fraction > 1:
            high = q
        else:
            low = q
    equity = equity_before * ((low + high) / 2)
    targets = tuple(weight * equity for weight in weights)
    turnover = _sum(abs(target - position) for target, position in zip(targets, positions))
    fee = fee_rate * turnover
    return Rebalance(targets, (1 - weight_sum) * equity, equity, turnover, fee)


def simulate(weekly_returns, weekly_weights, fee_rate, initial_cash=1000.0):
    """Simulate paired weeks and liquidate; all return and weight vectors align."""
    fee_rate = _rate(fee_rate)
    cash = _nonnegative(initial_cash, "initial_cash")
    returns = tuple(tuple(row) for row in weekly_returns)
    weights = tuple(tuple(row) for row in weekly_weights)
    if len(returns) != len(weights):
        raise ValueError("weekly returns and weights must have equal length")
    size = len(weights[0]) if weights else 0
    positions = (0.0,) * size
    weeks = []
    for returns_row, weights_row in zip(returns, weights):
        if len(returns_row) != size or len(weights_row) != size:
            raise ValueError("all weekly vectors must have the same length")
        returns_row = tuple(_number(value, "return") for value in returns_row)
        if any(value < -1 for value in returns_row):
            raise ValueError("returns must be at least -1")
        trade = rebalance(positions, cash, weights_row, fee_rate)
        positions = tuple(position * (1 + value) for position, value in zip(trade.positions, returns_row))
        end_equity = _sum((*positions, trade.cash))
        cash = trade.cash
        weeks.append(Week(trade, positions, end_equity))
    terminal_turnover = _sum(positions)
    terminal_fee = fee_rate * terminal_turnover
    final_cash = _sum((cash, terminal_turnover - terminal_fee))
    return Result(tuple(weeks), terminal_turnover, terminal_fee, final_cash)
