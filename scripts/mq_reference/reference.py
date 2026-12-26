"""Unabhängige Referenz: Deflated Sharpe Ratio (Bailey/Lopez de Prado 2014).

Nur Standardbibliothek, keine Datenzugriffe. Offline-Forschung, nie mergen.
"""
from __future__ import annotations

import math
from statistics import NormalDist

EULER_GAMMA = 0.5772156649015329
_N = NormalDist()


def _moments(returns):
    """Mittel, Stichprobenstd (ddof=1), Schiefe, Pearson-Kurtosis (Normal=3).

    Schiefe und Kurtosis: unkorrigierte zentrale standardisierte Momente
    (Divisor n, Standardabweichung ebenfalls mit Divisor n).
    """
    n = len(returns)
    mean = math.fsum(returns) / n
    dev = [x - mean for x in returns]
    m2 = math.fsum(d * d for d in dev) / n
    if m2 <= 0.0:
        raise ValueError("Renditen ohne Streuung")
    std = math.sqrt(math.fsum(d * d for d in dev) / (n - 1))
    skew = (math.fsum(d**3 for d in dev) / n) / m2**1.5
    kurt = (math.fsum(d**4 for d in dev) / n) / m2**2
    return mean, std, skew, kurt


def expected_max_sharpe(trials, variance):
    """Erwartetes Maximum der Sharpe-Ratios bei `trials` unabhängigen Versuchen
    unter H0 (Mittel 0), nicht annualisiert. Bei einem Versuch 0."""
    if trials < 1 or int(trials) != trials:
        raise ValueError("trials muss eine ganze Zahl >= 1 sein")
    if not variance >= 0.0 or math.isinf(variance):
        raise ValueError("variance muss endlich und >= 0 sein")
    if trials == 1:
        return 0.0
    n = float(trials)
    return math.sqrt(variance) * (
        (1.0 - EULER_GAMMA) * _N.inv_cdf(1.0 - 1.0 / n)
        + EULER_GAMMA * _N.inv_cdf(1.0 - 1.0 / (n * math.e))
    )


def dsr(returns, trials, variance):
    """Deflated Sharpe Ratio als Wahrscheinlichkeit in [0, 1].

    returns:  wöchentliche Dezimalrenditen (0.01 = 1 %), mindestens 3 Werte.
    trials:   Anzahl hypothetisch unabhängiger Versuche (ganzzahlig >= 1).
    variance: Varianz der nicht annualisierten (wöchentlichen) Sharpe-Ratios
              zwischen den Versuchen.
    """
    r = [float(x) for x in returns]
    if len(r) < 3:
        raise ValueError("mindestens 3 Renditen nötig")
    if not all(math.isfinite(x) for x in r):
        raise ValueError("Renditen müssen endlich sein (keine NaN/inf)")
    mean, std, skew, kurt = _moments(r)
    sr = mean / std
    sr0 = expected_max_sharpe(trials, variance)
    denom = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    if denom <= 0.0:
        raise ValueError("Nenner der SR-Standardabweichung nicht positiv")
    z = (sr - sr0) * math.sqrt(len(r) - 1) / math.sqrt(denom)
    return _N.cdf(z)
