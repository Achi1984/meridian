"""M18.24 unabhängige Referenz (nur Standardbibliothek, ohne Datenzugriff).

Annahmen (methodisch, keine Rohdatenbestätigung):
- amt: bereits teilgewichteter Einstiegsnominalwert in USDT (Short).
- exit_ratio: Ausstiegskurs / Einstiegskurs (bereits teilgewichtet).
- funding: vorzeichenbehaftetes kumuliertes Funding je Einstieg als Anteil von amt;
  positiv verdient der Short.
- fee: einfache Kostenrate je Seite; Einstieg auf amt, Ausstieg auf amt*exit_ratio.
"""
from datetime import date


def short(amt, exit_ratio, funding, fee):
    """Netto-USDT eines Shorts."""
    gross = amt * (1.0 - exit_ratio)
    fund = amt * funding
    costs = fee * amt + fee * amt * exit_ratio
    return gross + fund - costs


def _check(pnls, weeks):
    if len(pnls) != len(weeks):
        raise ValueError("pnls und weeks müssen gleich lang sein")
    for w in weeks:
        d = date.fromisoformat(w)
        if d.weekday() != 0:
            raise ValueError(f"kein Montag: {w}")


def stress(pnls, weeks):
    """(gesamt, ohne 5 beste positive Wochen, ohne 10 beste positive Trades, ohne Vereinigung).

    Gleichstand: frühere Woche bzw. frühere Listenposition wird zuerst entfernt.
    """
    _check(pnls, weeks)
    n = len(pnls)
    total = sum(pnls)
    wk = {}
    for p, w in zip(pnls, weeks):
        wk[w] = wk.get(w, 0.0) + p
    pos_weeks = sorted((w for w, s in wk.items() if s > 0), key=lambda w: (-wk[w], w))
    drop_weeks = set(pos_weeks[:5])
    pos_trades = sorted((i for i in range(n) if pnls[i] > 0), key=lambda i: (-pnls[i], i))
    drop_trades = set(pos_trades[:10])

    def rest(drop):
        return sum(pnls[i] for i in range(n) if i not in drop)

    by_week = {i for i in range(n) if weeks[i] in drop_weeks}
    return (total, rest(by_week), rest(drop_trades), rest(by_week | drop_trades))


def holm(p):
    """Holm-Bonferroni-angepasste p-Werte (monoton, max. 1), Reihenfolge wie Eingabe."""
    m = len(p)
    for v in p:
        if not 0.0 <= v <= 1.0:
            raise ValueError("p außerhalb [0,1]")
    order = sorted(range(m), key=lambda i: (p[i], i))
    out = [0.0] * m
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * p[i]))
        out[i] = run
    return out
