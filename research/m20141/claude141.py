"""M20.141 Vorabentscheidung: Veto bei negativer Altcoin-Rendite unter BTC."""
import math


def _ok(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def block(asset, btc):
    """True bei fehlendem/nicht endlichem Wert oder asset < 0 und asset < btc."""
    if not _ok(asset) or not _ok(btc):
        return True
    return asset < 0 and asset < btc
