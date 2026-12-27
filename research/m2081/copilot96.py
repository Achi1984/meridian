import math


def allow(peers=None, asset=None, btc=None):
    if not isinstance(peers, list) or len(peers) != 5:
        return False

    try:
        values = (*peers, asset, btc)
        if any(isinstance(value, bool) or not math.isfinite(value) for value in values):
            return False

        return sum(peer > 0 for peer in peers) >= 3 and asset > btc
    except (TypeError, ValueError, OverflowError):
        return False

