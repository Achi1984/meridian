"""Descriptive V12 research statistics for finalized, cost-inclusive trades."""
from math import fsum, isfinite
from random import Random


def _net(t):
    value = t["net"]
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError("finite net USDT required")
    return value


def _p95(values):
    """Circular blocks preserve some serial dependence. No resizing or intratrade marks."""
    n = len(values)
    if n == 0:
        return None
    block = min(5, max(1, n // 2))
    rng = Random(12001)
    draws = []
    for _ in range(1000):
        equity = peak = 1000.
        worst = 0.
        for offset in range(0, n, block):
            start = rng.randrange(n)
            for i in range(min(block, n - offset)):
                equity += values[(start + i) % n]
                peak = max(peak, equity)
                worst = max(worst, (peak - equity) / peak)
                if equity <= 0:
                    break
            if equity <= 0:
                break
        draws.append(min(1., worst))
    return sorted(draws)[949]


def evaluate(trades):
    """Bootstrapped 95th-percentile drawdown as a fraction of peak equity."""
    groups = {}
    values = []
    for t in sorted(trades, key=lambda row: row["exit_time"]):
        net = _net(t)
        values.append(net)
        groups.setdefault(t.get("regime", "unknown"), []).append(net)
    return dict(regimes={k: dict(net=fsum(v), count=len(v)) for k, v in groups.items()},
                mc_p95_dd=_p95(values))


def forward(results: dict, start_ms: int, end_ms: int):
    """Use a frozen universe and the same cost schedule for all variants.

    Expanding training from 50%, then five 10% time blocks. Entries at a
    boundary belong to the next block. Decisions use only realized PnL at
    cutoff. Boundary-crossing trades are excluded from block PnL, not
    retroactively closed. This compares closed trades from independent
    accounts and is not an executable switch portfolio.
    """
    if type(start_ms) is not int or type(end_ms) is not int or end_ms - start_ms < 10:
        raise ValueError("need at least ten ms")
    for rows in results.values():
        for t in rows:
            if (type(t["entry_time"]) is not int or type(t["exit_time"]) is not int
                    or t["entry_time"] >= t["exit_time"]):
                raise ValueError("invalid closed trade timestamps")

    def within(rows, start, end):
        return [_net(t) for t in rows if start <= t["entry_time"] and t["exit_time"] <= end]

    times = [start_ms + (end_ms - start_ms) * i // 10 for i in range(5, 11)]
    folds = []
    for cutoff, stop in zip(times, times[1:]):
        scores = {k: fsum(pnl) for k, rows in results.items()
                  if (pnl := within(rows, start_ms, cutoff))}
        selected = min(scores, key=lambda k: (-scores[k], k), default=None)
        test = within(results[selected], cutoff, stop) if selected is not None else []
        folds.append(dict(start_ms=cutoff, end_ms=stop, variant=selected,
                          train_net=scores.get(selected), count=len(test), net=fsum(test)))
    return dict(folds=folds, count=sum(f["count"] for f in folds),
                net=fsum(f["net"] for f in folds))
