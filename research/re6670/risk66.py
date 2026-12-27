"""RE66: unabhängige Referenz für ein Risikobudget (nur stdlib, synthetische Daten)."""
import math
import statistics

WINDOW = 252


def weight(strategy, benchmark):
    """min(1, Stichproben-Std der letzten 252 Renditen von strategy / von benchmark).

    Beide Listen: chronologische Tagesrenditen als float, gleich lang.
    ValueError bei ungleicher Länge, weniger als 2 Werten, nicht endlichen
    Werten oder Nulldivision (Benchmark-Std == 0).
    """
    if len(strategy) != len(benchmark):
        raise ValueError("Listen müssen gleich lang sein")
    s = [float(x) for x in strategy[-WINDOW:]]
    b = [float(x) for x in benchmark[-WINDOW:]]
    if len(s) < 2:
        raise ValueError("mindestens 2 Renditen nötig")
    if not all(math.isfinite(x) for x in s + b):
        raise ValueError("Renditen müssen endlich sein")
    denom = statistics.stdev(b)
    if denom == 0:
        raise ValueError("Benchmark-Standardabweichung ist 0")
    return min(1.0, statistics.stdev(s) / denom)
