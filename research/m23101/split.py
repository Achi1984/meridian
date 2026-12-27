"""M23.101 Teilverkauf: Bewertung bei teilweisem Ausstieg (synthetisch, nur stdlib)."""
import math

N = 289
CHECK = 96
EXIT = 97


def split(net):
    """net: 289 endliche Zahlen (kumulativer Nettogewinn bei sofortigem Ausstieg).

    Bis inkl. Index 97 unverändert. Danach, falls net[96] > 0, je i
    0.5*net[97] + 0.5*net[i], sonst konstant net[97]. Sonst ValueError.
    """
    try:
        values = list(net)
    except TypeError as exc:
        raise ValueError("net muss eine Liste sein") from exc
    if len(values) != N:
        raise ValueError(f"net braucht genau {N} Werte")
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError("net enthält keine endliche Zahl")
    out = values[:EXIT + 1]
    if values[CHECK] > 0:
        out += [0.5 * values[EXIT] + 0.5 * values[i] for i in range(EXIT + 1, N)]
    else:
        out += [values[EXIT]] * (N - EXIT - 1)
    return out
