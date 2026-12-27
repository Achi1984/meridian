"""M22.01 Referenz: Reserve vor Kernorder (synthetisch, nur stdlib)."""
import math


def _num(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} muss eine endliche Zahl sein")
    return value


def weight(core, sat, holding, planned, target):
    core = _num("core", core)
    sat = _num("sat", sat)
    holding = _num("holding", holding)
    planned = _num("planned", planned)
    target = _num("target", target)
    if core < 0:
        raise ValueError("core muss >= 0 sein")
    if sat <= 0:
        raise ValueError("sat muss > 0 sein")
    if not 0 <= holding <= core:
        raise ValueError("holding muss in [0, core] liegen")
    if not 0 <= planned <= core:
        raise ValueError("planned muss in [0, core] liegen")
    if not 0 <= target <= 1:
        raise ValueError("target muss in [0, 1] liegen")
    return min(target, max(0, (0.4 * (core + sat) - max(holding, planned)) / sat))
