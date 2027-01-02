"""Offline reference decomposition of Guide810 fills at triple costs."""

from math import fsum


def _index(fills):
    indexed = {}
    for start, coin, amount, end, net, cost in fills:
        key = (start, coin, end)
        if key in indexed:
            raise ValueError(f"duplicate fill key: {key!r}")
        indexed[key] = net - 2 * cost
    return indexed


def decompose(old, new):
    """Return signed contributions to stressed new minus old PnL.

    Matched keys contribute their entire value difference to ``resized``,
    including any change in net or cost with unchanged amount. Added and
    removed fills contribute their new value and negative old value.
    """
    old_values = _index(old)
    new_values = _index(new)
    return {
        "resized": fsum(value - old_values[key] for key, value in new_values.items()
                        if key in old_values),
        "added": fsum(value for key, value in new_values.items()
                      if key not in old_values),
        "removed": fsum(-value for key, value in old_values.items()
                        if key not in new_values),
    }
