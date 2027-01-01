"""Synthetic, offline reference for synchronous price PnL; no execution interface.

Run the synthetic checks with ``python -B -m unittest -v`` in this directory.
There is no historical input, data retrieval, strategy selection or activation.
The caller supplies the unchanged modeled trades, already-scaled quantities and
net results, and one shared dictionary of confirmed 1-minute trade OHLC.
Indices denote consecutive UTC minutes; a bar is labeled by its opening minute.
The modeled entry is at that minute's open. No price PnL is charged at entry;
each subsequent minute close is marked relative to entry_fill. Exit net includes
all fees, slippage and funding and replaces the open price PnL at completion.
The supplied net is not independently reconciled against those costs. A snapshot
at minute N contains closes of minute N-1 and all completions at that boundary.

Open exits are booked at the terminal bar's open; close exits at its close.
For a stop/target supply the implied pre-slippage price, the crossing direction
and the first triggering minute. Gap-through exits are rejected as unresolved.
When the threshold equals the open, the exit is booked at the open. Otherwise
its actual intraminute time and the order of its
extrema are unknown. Net is booked at that minute's end for the synchronous
report, not as evidence of the actual execution time. For this bar the
guaranteed and possible pre-slippage price extrema bound the unknown order.
The caller must establish any competing stop/target rules independently; this
reference checks only the supplied exit threshold. Neither
per-position extreme is summed into a portfolio drawdown. A terminal bar is
required even for an open exit to verify the modeled exit price.

This is a control for synthetic inputs, not a reconstruction of the 39 trades,
an execution proof, a margin estimate, or evidence of operational readiness.
"""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Bar:
    open: float
    high: float
    low: float
    close: float


@dataclass(frozen=True)
class Trade:
    name: str
    asset: str
    side: int
    start: int
    exit_minute: int
    exit_kind: str
    entry_fill: float
    quantity: float
    net: float
    exit_price: float | None = None
    touch_direction: int = 0


def wld_quantity(entry_mid, nominal=100):
    if not math.isfinite(entry_mid) or entry_mid <= 0 or not math.isfinite(nominal) or nominal <= 0:
        raise ValueError("invalid WLD entry mid or nominal")
    return nominal / entry_mid


def _validate_bar(bar):
    values = (bar.open, bar.high, bar.low, bar.close)
    if (not all(math.isfinite(x) and x > 0 for x in values)
            or bar.low > min(bar.open, bar.close)
            or bar.high < max(bar.open, bar.close)):
        raise ValueError("invalid OHLC")


def _pnl(trade, price):
    return trade.side * trade.quantity * (price - trade.entry_fill)


def _touch(bar, price, direction):
    return bar.high >= price if direction == 1 else bar.low <= price


def evaluate(trades, bars):
    """Minute indices are integers; bars[(asset, minute)] are confirmed trade OHLC.

    An open exit occurs at the start of exit_minute; close and touch exits
    are booked at its end. Touch time within that minute is unknown.
    """
    trades = list(trades)
    if len({t.name for t in trades}) != len(trades):
        raise ValueError("duplicate trade name")
    exits, extremes = {}, {}
    for t in trades:
        if (t.side not in (-1, 1) or type(t.start) is not int
                or type(t.exit_minute) is not int or t.start > t.exit_minute
                or t.exit_kind not in ("open", "close", "touch")
                or not all(math.isfinite(x) for x in (t.entry_fill, t.quantity, t.net))
                or t.entry_fill <= 0 or t.quantity <= 0):
            raise ValueError("invalid trade")
        if (t.exit_price is None or not math.isfinite(t.exit_price)
                or t.exit_price <= 0):
            raise ValueError("exit requires pre-slippage model price")
        selected = []
        for minute in range(t.start, t.exit_minute + 1):
            bar = bars.get((t.asset, minute))
            if bar is None:
                raise ValueError(f"missing minute: {t.asset} {minute}")
            _validate_bar(bar)
            selected.append(bar)
        exit_at_open = t.exit_kind == "open"
        if t.exit_kind == "touch":
            if t.touch_direction not in (-1, 1):
                raise ValueError("touch requires crossing direction")
            if any(_touch(b, t.exit_price, t.touch_direction) for b in selected[:-1]):
                raise ValueError("exit touched before terminal minute")
            if not _touch(selected[-1], t.exit_price, t.touch_direction):
                raise ValueError("exit not touched in terminal minute")
            at_open = t.touch_direction * (selected[-1].open - t.exit_price)
            if at_open > 0 and not math.isclose(selected[-1].open, t.exit_price,
                                                 rel_tol=1e-9, abs_tol=1e-12):
                raise ValueError("unresolved gap-through exit")
            exit_at_open = math.isclose(selected[-1].open, t.exit_price,
                                        rel_tol=1e-9, abs_tol=1e-12)
        elif not math.isclose(t.exit_price, getattr(selected[-1], t.exit_kind),
                              rel_tol=1e-9, abs_tol=1e-12):
            raise ValueError("model exit price does not match terminal bar")

        # Terminal touch OHLC cannot establish whether the adverse extreme
        # happened before or after the touch.
        completed = selected[:-1]
        terminal = selected[-1]
        adverse = [t.entry_fill]
        adverse.extend(b.low if t.side == 1 else b.high for b in completed)
        terminal_open = terminal.open
        adverse.append(terminal_open)
        if t.exit_kind == "close":
            adverse.append(terminal.low if t.side == 1 else terminal.high)
        if t.exit_kind == "touch" and not exit_at_open:
            adverse.append(t.exit_price)
        guaranteed = min(_pnl(t, p) for p in adverse)
        possible = guaranteed
        if t.exit_kind == "touch" and not exit_at_open:
            possible = min(possible, _pnl(t, terminal.low if t.side == 1 else terminal.high))
        extremes[t.name] = {"guaranteed": guaranteed, "possible": possible,
                            "ambiguous": t.exit_kind == "touch" and not exit_at_open}
        exits[t.name] = t.exit_minute + (not exit_at_open)

    times = sorted({time for t in trades for time in
                    range(t.start, exits[t.name] + 1)})
    snapshots = []
    high = drawdown = 0.0
    for time in times:
        realized = sum(t.net for t in trades if exits[t.name] <= time)
        opened = {}
        for t in trades:
            if t.start <= time < exits[t.name]:
                price = t.entry_fill if time == t.start else bars[(t.asset, time - 1)].close
                opened[t.name] = _pnl(t, price)
        equity = realized + sum(opened.values())
        high = max(high, equity)
        drawdown = max(drawdown, high - equity)
        snapshots.append({"minute": time, "realized": realized, "open": opened,
                          "equity": equity, "drawdown": high - equity})
    return {"snapshots": snapshots, "max_drawdown": drawdown, "extremes": extremes}


def common_shock(trades, asset_returns):
    """One signed return per asset, applied to all its positions without netting."""
    result = {}
    for t in trades:
        if t.name in result:
            raise ValueError("duplicate trade name")
        change = asset_returns[t.asset]
        if not math.isfinite(change) or change < -1:
            raise ValueError("invalid shock")
        result[t.name] = t.side * t.quantity * t.entry_fill * change
    return {"positions": result, "total": sum(result.values())}


def simultaneous_losses(result, names):
    names = tuple(names)
    if len(names) < 2 or len(set(names)) != len(names):
        raise ValueError("specify distinct positions")
    return [s for s in result["snapshots"]
            if all(name in s["open"] and s["open"][name] < 0 for name in names)]
