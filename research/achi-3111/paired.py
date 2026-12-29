"""Offline mechanical checks only. Two fabricated spot return streams, no exchange I/O."""
from dataclasses import asdict, dataclass
from math import isfinite, sqrt
from statistics import mean, pstdev
import json

LOOKBACK = 8
CALIBRATION = 48
INITIAL = 1000.0
# Synthetic one-way fee, half spread and adverse slippage in basis points.
COST = (10, 5, 10)


def fixture():
    """Each pair is one fictional BTC/ETH bar. No prices or calendar data."""
    up = [(0.01, 0.015), (0.008, 0.012), (-0.004, 0.002), (0.012, 0.005)]
    split = [(0.01, -0.02), (0.002, 0.008), (-0.006, -0.01), (0.012, -0.005)]
    choppy = [(0.04, 0.06), (-0.03, -0.05), (0.02, 0.04), (-0.01, -0.02)]
    crash = [(-0.08, -0.11), (-0.05, -0.03), (0.03, -0.02), (-0.01, 0.02)]
    calibration = (up * 2 + split + choppy) * 3
    assert len(calibration) == CALIBRATION
    return calibration + up * 4 + crash + split * 4 + choppy * 5 + up * 3 + crash


def signals(returns, t):
    # At start of bar t only use bars through t-2. t-1 is the execution lag.
    if not LOOKBACK + 1 <= t < len(returns):
        raise ValueError("insufficient history or missing execution bar")
    history = returns[t - LOOKBACK - 1:t - 1]
    result = []
    for asset in range(2):
        series = [bar[asset] for bar in history]
        growth = 1.0
        for change in series:
            growth *= 1 + change
        result.append((0.49 if growth > 1 else 0.0, pstdev(series)))
    return result


def target(signal, mode, scale=1.0):
    if mode not in ("trend", "cap", "matched", "defensive"):
        raise ValueError(mode)
    weights = [w for w, _ in signal]
    if mode == "matched":
        weights = [w * scale for w in weights]
    if mode in ("cap", "defensive") and sum(weights) > 0.60:
        weights = [0.30, 0.30]
    if mode == "defensive":
        weights = [w * (0.5 if vol > 0.025 else 1.0)
                   for w, (_, vol) in zip(weights, signal)]
    return weights


def calibration_scale(returns):
    # Equal RMS loss from a parallel 5% fall on the calibration bars only.
    energy = {}
    for mode in ("trend", "cap"):
        energy[mode] = mean((0.05 * sum(target(signals(returns, t), mode))) ** 2
                            for t in range(LOOKBACK + 1, CALIBRATION))
    if not energy["trend"]:
        raise ValueError("no calibration exposure")
    return sqrt(energy["cap"] / energy["trend"])


@dataclass(frozen=True)
class Result:
    net: float
    costs: float
    max_drawdown_pct: float
    rms_shock_pct: float
    bars: int
    joint_signals: int


def run(returns, mode, stress=1):
    if stress not in (1, 2) or len(returns) <= CALIBRATION:
        raise ValueError("invalid cost scenario or no evaluation bars")
    for pair in returns:
        if len(pair) != 2 or not all(type(r) in (float, int) and isfinite(r) and -1 < r < 1
                                     for r in pair):
            raise ValueError("invalid synthetic pair")
    scale = calibration_scale(returns) if mode == "matched" else 1.0
    fee = stress * sum(COST) / 10000
    cash, peak = INITIAL, INITIAL
    holdings = [0.0, 0.0]
    costs = drawdown = joint = 0
    shocks = []
    for t in range(CALIBRATION, len(returns)):
        signal = signals(returns, t)
        joint += int(all(w > 0 for w, _ in signal))
        opening = cash + sum(holdings)
        if mode == "hold":
            # 50/50 buy and hold. Reserve purchase costs once.
            desired = ([opening / (2 * (1 + fee))] * 2
                       if t == CALIBRATION else holdings)
        else:
            desired = [opening * w for w in target(signal, mode, scale)]
        cost = sum(abs(a - b) for a, b in zip(desired, holdings)) * fee
        cash = opening - sum(desired) - cost
        if cash < -1e-9:
            raise ArithmeticError("unfunded purchases")
        costs += cost
        shocks.append(5 * sum(desired) / opening)
        holdings = [v * (1 + r) for v, r in zip(desired, returns[t])]
        close = cash + sum(holdings)
        if t == len(returns) - 1:
            exit_cost = fee * sum(holdings)
            costs += exit_cost
            close -= exit_cost
        peak = max(peak, close)
        drawdown = max(drawdown, 100 * (1 - close / peak))
    return Result(close - INITIAL, costs, drawdown,
                  sqrt(mean(x * x for x in shocks)), len(shocks), joint)


if __name__ == "__main__":
    for stress in (1, 2):
        for mode in ("trend", "matched", "cap", "defensive", "hold"):
            report = {k: round(v, 4) for k, v in asdict(run(fixture(), mode, stress)).items()}
            print(json.dumps(dict(synthetic_only=True, mode=mode, stress=stress, **report)))
