"""Unabhängige Punktprüfung (M14.42): reine Referenzfunktion ohne Abhängigkeiten."""


def score(btc_return, volatility, positive, total, turnover):
    """Gibt 0 bis 4 Punkte zurück, je ein Punkt pro erfülltem Kriterium."""
    points = 0
    if btc_return > 0:
        points += 1
    if volatility <= 0.05:
        points += 1
    if 2 * positive >= total:
        points += 1
    if turnover >= 1_000_000:
        points += 1
    return points
