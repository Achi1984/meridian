"""TTF30 Referenzfunktion: Phase und Ranking (#3793). Nur stdlib, keine Daten, keine Orders.

Eingabe: dict Symbol -> dict {datetime.date: Schlusskurs} (abgeschlossene Tageskerzen).
Signal am Sonntagsschluss, Umsetzung zum Montagsopen (= Sonntagsschluss, Näherung
auf Tagesbasis). Gewichte gelten bis zum nächsten Sonntagsschluss.
"""
from datetime import timedelta

BTC = "BTC"
ALTS = ("ETH", "SOL", "XRP", "ADA", "BNB")
ORDER = (BTC,) + ALTS  # Reihenfolge bei Gleichstand
MIN_DAYS = 200
COSTS_BP = (7, 14)  # Kosten je Seite in Basispunkten auf gehandelten Nominalwert
FIRST_YEAR, LAST_YEAR = 2022, 2026


def common_series(closes):
    """Validiert und liefert (sortierte gemeinsame Tage, {Symbol: [Kurse]}).

    Fehler bei fehlendem Symbol, nicht positiven/nicht endlichen Kursen,
    weniger als 200 gemeinsamen Tagen oder Lücken in den gemeinsamen Tagen.
    """
    for s in ORDER:
        if s not in closes:
            raise ValueError(f"Symbol fehlt: {s}")
    days = set(closes[BTC])
    for s in ORDER:
        for d, p in closes[s].items():
            if not (p == p and p > 0 and p != float("inf")):
                raise ValueError(f"Kurs nicht positiv: {s} {d}")
        days &= set(closes[s])
    days = sorted(days)
    if len(days) < MIN_DAYS:
        raise ValueError(f"nur {len(days)} gemeinsame Tage, mindestens {MIN_DAYS}")
    for a, b in zip(days, days[1:]):
        if b - a != timedelta(days=1):
            raise ValueError(f"Datenlücke zwischen {a} und {b}")
    return days, {s: [closes[s][d] for d in days] for s in ORDER}


def _sma(x, i, n):
    return sum(x[i - n + 1:i + 1]) / n


def target_weights(series, i):
    """Zielgewichte {Symbol: Anteil} am Index i (Sonntagsschluss). Rest ist Cash."""
    if i < 199:
        raise ValueError("weniger als 200 Tage Historie")
    btc = series[BTC]
    above200 = btc[i] > _sma(btc, i, 200)
    above50 = btc[i] > _sma(btc, i, 50)
    strong = [a for a in ALTS if series[a][i] > _sma(series[a], i, 50)]
    broad = len(strong) >= 3
    if above200 and broad:
        best, best_r = None, btc[i] / btc[i - 60] - 1
        for a in strong:  # ORDER-Reihenfolge, strikt größer -> Gleichstand bleibt vorne
            r = series[a][i] / series[a][i - 60] - 1
            if r > best_r:
                best, best_r = a, r
        return {best: 0.5, BTC: 0.5} if best else {BTC: 1.0}
    if above200:
        return {BTC: 0.5}
    if above50 and broad:
        return {BTC: 0.5}
    return {}


def _turnover(old, new):
    return sum(abs(new.get(s, 0.0) - old.get(s, 0.0)) for s in set(old) | set(new))


def backtest(closes, cost_bp):
    """Wöchentlicher Lauf Strategie, SMA200-Wochen und Hold (BTC) für 2022-2026.

    Gibt dict Name -> {"equity": Endwert (Start 1.0), "weeks": n} zurück.
    """
    days, series = common_series(closes)
    sundays = [i for i, d in enumerate(days)
               if d.weekday() == 6 and i >= 199 and FIRST_YEAR <= d.year <= LAST_YEAR]
    fee = cost_bp / 10000.0
    eq = {"strategie": 1.0, "sma200": 1.0, "hold": 1.0}
    prev = {"strategie": {}, "sma200": {}, "hold": {}}
    weeks = 0
    for k in range(len(sundays) - 1):
        i, j = sundays[k], sundays[k + 1]
        if days[j] - days[i] != timedelta(days=7):
            continue
        btc = series[BTC]
        w = {
            "strategie": target_weights(series, i),
            "sma200": {BTC: 1.0} if btc[i] > _sma(btc, i, 200) else {},
            "hold": {BTC: 1.0},
        }
        for name, wt in w.items():
            cost = _turnover(prev[name], wt) * fee
            ret = sum(x * (series[s][j] / series[s][i] - 1) for s, x in wt.items())
            eq[name] *= (1 - cost) * (1 + ret)
            prev[name] = wt
        weeks += 1
    return {n: {"equity": v, "weeks": weeks} for n, v in eq.items()}


def compare(closes):
    return {bp: backtest(closes, bp) for bp in COSTS_BP}
