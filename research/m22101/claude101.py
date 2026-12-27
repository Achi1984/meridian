"""M22.101: gleiche Signalgewichte je (symbol, side, at)."""
import math
from numbers import Real


def _fail(msg):
    raise ValueError(msg)


def _finite(x):
    return isinstance(x, Real) and not isinstance(x, bool) and math.isfinite(x)


def group(rows):
    """Mittel von net/size je (symbol, side, at); ungültige Eingabe -> ValueError."""
    if isinstance(rows, (str, bytes, dict)):
        _fail("rows muss eine Liste von Tupeln sein")
    try:
        rows = list(rows)
    except TypeError:
        _fail("rows muss iterierbar sein")
    acc = {}
    for row in rows:
        if not isinstance(row, tuple) or len(row) != 5:
            _fail("Zeile muss ein 5er-Tupel sein")
        symbol, side, at, net, size = row
        if not isinstance(symbol, str):
            _fail("symbol muss str sein")
        if isinstance(side, bool) or not isinstance(side, int) or side not in (1, -1):
            _fail("side muss +1 oder -1 sein")
        if isinstance(at, bool) or not isinstance(at, int) or at <= 0:
            _fail("at muss positive int sein")
        if not _finite(net):
            _fail("net muss endlich sein")
        if not _finite(size) or size <= 0:
            _fail("size muss positiv und endlich sein")
        value = net / size
        if not math.isfinite(value):
            _fail("net/size nicht endlich")
        acc.setdefault((symbol, side, at), []).append(value)
    return {k: math.fsum(v) / len(v) for k, v in acc.items()}
