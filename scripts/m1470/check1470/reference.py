"""Unabhängige Referenz für die Filterprüfung (M14.66–67)."""
import math


def _ok(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def blocks(ret24, high, close, oi65, oi5, funding):
    """Gibt (Preisfilter, OI/Funding-Filter) als zwei bool zurück."""
    first = (
        _ok(ret24) and _ok(high) and _ok(close)
        and ret24 >= 0.05 and close <= high * 0.99
    )
    second = (
        _ok(oi65) and oi65 > 0 and _ok(oi5) and oi5 > 0 and _ok(funding)
        and oi5 <= oi65 and funding > 0
    )
    return (bool(first), bool(second))
