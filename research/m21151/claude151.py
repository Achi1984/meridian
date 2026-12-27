"""M21.151: gemeinsames Monatslimit (40 % der Summe aus Kern und Satellit)."""
import math
from numbers import Real

LIMIT_SHARE = 0.4


def _check(name, value):
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
        raise ValueError(f"{name} muss eine endliche Zahl sein")
    return float(value)


def weight(core, sat, holding, target):
    core = _check("core", core)
    sat = _check("sat", sat)
    holding = _check("holding", holding)
    target = _check("target", target)
    if core < 0:
        raise ValueError("core muss >= 0 sein")
    if sat <= 0:
        raise ValueError("sat muss > 0 sein")
    if not 0 <= holding <= core:
        raise ValueError("holding muss in [0, core] liegen")
    if not 0 <= target <= 1:
        raise ValueError("target muss in [0, 1] liegen")
    return min(target, max(0.0, (LIMIT_SHARE * (core + sat) - holding) / sat))
