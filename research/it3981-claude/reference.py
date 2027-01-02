"""Unabhängige Referenz für BTC-Marktphasen (#3981). Nur Ganzzahlarithmetik."""

N = 228
SMA_LEN = 200
LAG = 28
STRESS_WINDOW = 7
RANGE_INTERVALS = 20


def _validate(prices):
    if not isinstance(prices, list):
        raise TypeError("prices muss eine Liste sein")
    if len(prices) != N:
        raise ValueError(f"genau {N} Schlusskurse erforderlich")
    for p in prices:
        if isinstance(p, bool) or not isinstance(p, int):
            raise TypeError("Kurse müssen ganze Cent-Beträge (int) sein")
        if p <= 0:
            raise ValueError("Kurse müssen positiv sein")


def classify(prices):
    """Liefert (base, phase); prices: 228 Cent-Schlusskurse, älteste zuerst."""
    _validate(prices)
    sum_now = sum(prices[N - SMA_LEN:])            # SMA200 am letzten Tag
    sum_then = sum(prices[N - LAG - SMA_LEN:N - LAG])  # SMA200 vor 28 Tagen
    last = prices[-1]
    above = last * SMA_LEN > sum_now               # strikt über SMA200
    rising = sum_now > sum_then                    # gleiche Länge, Summen vergleichbar
    base = ("oben" if above else "unten") + ("+" if rising else "-")

    peak = max(prices[-STRESS_WINDOW:])
    if (peak - last) * 10 >= peak:                 # Rückgang >= 10 %
        return base, "stress"

    window = prices[-(RANGE_INTERVALS + 1):]
    net = abs(window[-1] - window[0])
    path = sum(abs(b - a) for a, b in zip(window, window[1:]))
    if net * 5 <= path:                            # Netto <= 20 % des Pfads
        return base, "range"

    return base, {"oben+": "up", "oben-": "recovery",
                  "unten+": "correction", "unten-": "down"}[base]
