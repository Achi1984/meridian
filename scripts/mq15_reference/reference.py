"""Unabhängige Referenz für ALGO 240 (Offline-Forschung, nur Standardbibliothek)."""
from statistics import median

HOLD = 16
START = 100
FEE = 0.0007
NOMINAL = 1000.0


def signal(b, i):
    """Signal auf Bar i, nur mit Daten bis Bar i-1."""
    if i < START or i > len(b):
        return False
    p = b[i - 1]
    return (
        p["high"] >= 1.02 * b[i - 4]["open"]
        and p["close"] < p["open"]
        and p["close"] <= 0.995 * p["high"]
        and p["volume"] >= 1.5 * median(x["volume"] for x in b[i - 97:i - 1])
    )


def simulate(b, rates, factor, balance=1000.0):
    """Liste (entry_ms, exit_ms, net_USDT); Entry/Exit je zum open."""
    trades = []
    i = START
    n = len(b)
    while i < n:
        if i + HOLD >= n or not signal(b, i):
            i += 1
            continue
        j = i + HOLD
        notional = min(NOMINAL, balance)
        if notional <= 0:
            break
        entry, exit_ = b[i]["open"], b[j]["open"]
        qty = notional / entry
        net = qty * (exit_ - entry) - 2 * FEE * factor * notional
        for k in range(i + 1, j + 1):  # Eintritt exklusiv, Austritt inklusiv
            rate = rates.get(b[k]["time"])
            if rate is not None:
                net -= rate * qty * b[k]["open"]
        balance += net
        trades.append((b[i]["time"], b[j]["time"], net))
        i = j  # Exit vor zeitgleichem Entry: Bar j darf neu einsteigen
    return trades
