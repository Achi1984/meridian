"""M22.161 Referenz: Fehlausbruch und Erschöpfung (nur stdlib, synthetisch)."""
import math

N = 97


def _check(name, values):
    if not isinstance(values, (list, tuple)) or len(values) != N:
        raise ValueError(f"{name}: genau {N} Werte erforderlich")
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError(f"{name}: nur Zahlen erlaubt")
        if not math.isfinite(v) or v <= 0:
            raise ValueError(f"{name}: nur positive endliche Preise erlaubt")


def flags(highs, closes):
    """Gibt (fehlausbruch, erschoepfung) zurück."""
    _check("highs", highs)
    _check("closes", closes)
    if any(h < c for h, c in zip(highs, closes)):
        raise ValueError("high muss >= close sein")
    prior_max = max(highs[-21:-1])
    last_close = closes[-1]
    false_breakout = highs[-1] > prior_max and last_close <= prior_max
    exhaustion = last_close > closes[-97] and last_close <= closes[-5]
    return (false_breakout, exhaustion)
