"""Unabhängige Referenzimplementierung der Stoppausführung (#2333), synthetisch."""
from dataclasses import dataclass

MIN = 60
HOLD_H = 120
NOMINAL = 100.0
STOP_PCT = 0.10


@dataclass(frozen=True)
class Bar:
    t: int  # Sekunden, Minutenanfang
    o: float
    h: float
    l: float
    c: float


@dataclass(frozen=True)
class Result:
    valid: bool
    reason: str = ""
    stopped: bool = False
    entry: float = 0.0
    exit_price: float = 0.0
    exit_t: int = 0
    gross: float = 0.0
    fees: float = 0.0
    funding: float = 0.0

    @property
    def net(self):
        return self.gross - self.fees + self.funding


def check_continuous(bars, t0, t1):
    """Alle Minuten von t0 bis einschließlich t1 müssen vorhanden sein."""
    have = {b.t for b in bars}
    return all(t in have for t in range(t0, t1 + 1, MIN))


def stop_fill(threshold, trig_open, next_open, trig_high, stress=False):
    fill = max(threshold, trig_open, next_open)
    return max(fill, trig_high) if stress else fill


def funding_cash(qty, bars_by_t, settlements, t_entry, t_exit):
    """settlements: {zeit: satz}. Short erhält bei Satz > 0."""
    total = 0.0
    for t, rate in settlements.items():
        if t_entry < t <= t_exit:
            total += qty * bars_by_t[t - t % MIN].o * rate
    return total


def run_short(bars, t_entry, settlements=None, bp_side=10.0, stop=True, stress=False):
    settlements = settlements or {}
    by_t = {b.t: b for b in bars}
    t_hold = t_entry + HOLD_H * 3600
    if t_entry not in by_t:
        return Result(False, "kein Einstieg")
    if not check_continuous(bars, t_entry, t_hold):
        return Result(False, "Kurslücke")
    entry = by_t[t_entry].o
    qty = NOMINAL / entry
    threshold = entry * (1 + STOP_PCT)
    stopped = False
    exit_t, exit_p = t_hold, by_t[t_hold].o
    if stop:
        for t in range(t_entry, t_hold, MIN):
            b = by_t[t]
            if b.h >= threshold * (1 - 1e-12):
                nxt = by_t.get(t + MIN)
                if nxt is None:
                    return Result(False, "keine Folgeminute")
                exit_p = stop_fill(threshold, b.o, nxt.o, b.h, stress)
                exit_t = t + MIN
                stopped = True
                break
    gross = qty * (entry - exit_p)
    fees = 2 * NOMINAL * bp_side / 10000.0
    fund = funding_cash(qty, by_t, settlements, t_entry, exit_t)
    return Result(True, "", stopped, entry, exit_p, exit_t, gross, fees, fund)
