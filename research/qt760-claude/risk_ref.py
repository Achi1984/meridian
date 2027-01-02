"""Risikoreferenz QT759 (#3927): isolierte Forschung, nur Standardbibliothek."""

START_CAPITAL = 1000.0


def risk(pnl):
    """Liefert (längste Serie strikt negativer Ergebnisse, max. relativer Drawdown).

    pnl: Liste absoluter Gewinnbeträge, Verluste negativ. Null unterbricht die Serie.
    Drawdown als Bruchteil des bisherigen Höchststands der Equity (Start 1000).
    """
    longest = run = 0
    equity = peak = START_CAPITAL
    max_dd = 0.0
    for x in pnl:
        run = run + 1 if x < 0 else 0
        longest = max(longest, run)
        equity += x
        peak = max(peak, equity)
        max_dd = max(max_dd, (peak - equity) / peak)
    return longest, max_dd
