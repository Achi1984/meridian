"""Unabhängige Referenzprüfung: gescheiterter Ausbruch mit hohem Volumen."""


def failed(open_price, high, close, prior_high, volume, median_volume):
    """True genau bei roter Kerze, Ausbruch über prior_high, Schluss darunter, Volumen >= 2x Median."""
    values = (open_price, high, close, prior_high, volume, median_volume)
    if any(isinstance(v, bool) or v is None or not v > 0 for v in values):
        return False
    return bool(
        close < open_price
        and high > prior_high
        and close < prior_high
        and volume >= 2 * median_volume
    )
