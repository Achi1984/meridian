"""M23.61 dynamischer Ausstieg (synthetisch, nur stdlib)."""
import math

N = 289
CHECKS = range(96, 273, 16)


def _check(name, seq, positive):
    if not isinstance(seq, (list, tuple)) or len(seq) != N:
        raise ValueError(f"{name}: Liste der Länge {N} erwartet")
    for x in seq:
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            raise ValueError(f"{name}: Zahl erwartet")
        if not math.isfinite(x):
            raise ValueError(f"{name}: endliche Zahlen erwartet")
        if positive and x <= 0:
            raise ValueError(f"{name}: positive Werte erwartet")
        if not positive and name == "volumes" and x < 0:
            raise ValueError("volumes: nichtnegative Werte erwartet")


def exit_step(net, prices, volumes):
    _check("net", net, False)
    _check("prices", prices, True)
    _check("volumes", volumes, False)
    for i in CHECKS:
        if (net[i] <= 0
                or prices[i] <= prices[i - 16]
                or sum(volumes[i - 16:i]) < sum(volumes[i - 32:i - 16])):
            return i + 1
    return 288
