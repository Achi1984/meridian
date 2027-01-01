"""Guide560 · Unabhängige Referenz für die 2-ATR-Entscheidung (#3755)."""


def veto(bars):
    """bars: 21 abgeschlossene 4h-Kerzen, chronologisch [timestamp, open, high, low, close].

    True, wenn Schluss vor sechs Kerzen minus letzter Schluss >= 2 * ATR20.
    ATR20 = arithmetischer Mittelwert der True Range der letzten 20 Kerzen.
    """
    if len(bars) != 21:
        raise ValueError("genau 21 Kerzen erforderlich")
    trs = []
    for prev, cur in zip(bars[:-1], bars[1:]):
        high, low, prev_close = cur[2], cur[3], prev[4]
        trs.append(max(high - low, abs(high - prev_close), abs(low - prev_close)))
    atr = sum(trs) / 20
    return bars[-7][4] - bars[-1][4] >= 2 * atr
