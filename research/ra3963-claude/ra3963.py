"""Unabhängige Gegenrechnung #3963: feste Gleichgewichtung, wöchentliche Umschichtung.
Eigene Implementierung, nur Standardbibliothek. Bekannte Entwicklungsdaten, keine Handelsfreigabe."""
import csv, itertools, datetime as dt, json, sys
from pathlib import Path

HERE = Path(__file__).parent
NAMES = ['TTF135', 'ALGO120', 'WLD', 'RE134']
COST = {7: 0.0007, 21: 0.0021}
YEARS = (2024, 2025, 2026)


def rebalance(nav_assets, weights, rate):
    """Zielwert je Bein = w*(V-fee), fee = rate*sum|Ziel-Bestand|. Exakte Lösung per Bisektion."""
    v = sum(nav_assets)
    def g(f):
        return f - rate * sum(abs(w * (v - f) - h) for w, h in zip(weights, nav_assets))
    lo, hi = 0.0, v  # g(0)<=0, g(v)>=0, g streng steigend (Steigung >= 1-rate)
    for _ in range(200):
        mid = (lo + hi) / 2
        if g(mid) > 0: hi = mid
        else: lo = mid
    fee = (lo + hi) / 2
    return [w * (v - fee) for w in weights], fee


def run(returns, weights, rate, start=1000.0):
    """returns: Liste von Wochenrenditen-Tupeln je Bein. Start aus Cash, Endverkauf bezahlt.
    Rückgabe: (Netto, Wochen-DD, Vermögensreihe)."""
    n = len(weights)
    hold = [0.0] * n
    cash = start
    curve = [start]
    for k, r in enumerate(returns):
        target, fee = rebalance(hold, weights, rate) if k else _start(cash, weights, rate)
        hold = [t * (1 + x) for t, x in zip(target, r)]
        cash = 0.0
        curve.append(sum(hold))
    sale = sum(hold) - rate * sum(hold)  # Endverkauf: alles zum Drift-Bestand
    curve[-1] = sale
    peak, dd = curve[0], 0.0
    for x in curve:
        peak = max(peak, x)
        dd = min(dd, x / peak - 1)
    return sale, dd, curve


def _start(cash, weights, rate):
    # Bestand 0, Vermögen = cash: Ziel w*(cash-fee), fee = rate*sum(Ziel) = rate*(cash-fee)*sum(w)
    s = sum(weights)
    fee = rate * s * cash / (1 + rate * s)
    return [w * (cash - fee) for w in weights], fee


def load():
    """Panel wie ttf330/portfolio.py: 47 Montage je Jahr ab erstem Montag, Bewertung Wochen 27-47."""
    def rd(f):
        with open(HERE / 'data' / f, newline='') as fh: return list(csv.DictReader(fh))
    m = {r['week']: r for r in rd('market330.csv')}
    re = {r['monday']: r for r in rd('re134.csv')}
    nav = {r['day']: r for r in rd('nav.csv')}
    panel = {}
    for bp in (7, 21):
        rows = {}
        for y in YEARS:
            d = dt.date(y, 1, 1)
            while d.weekday(): d += dt.timedelta(1)
            for i in range(47):
                mon = d + dt.timedelta(7 * i)
                key = mon.isoformat()
                sun, prev = mon + dt.timedelta(6), mon - dt.timedelta(1)
                if key not in m or key not in re or sun.isoformat() not in nav or prev.isoformat() not in nav:
                    raise ValueError('fehlende Woche ' + key)
                ttf = float(nav[sun.isoformat()][str(bp)]) / float(nav[prev.isoformat()][str(bp)]) - 1
                sfx = '' if bp == 7 else '3'
                rows[key] = (ttf, float(m[key]['ALGO' + sfx]), float(m[key]['WLD' + sfx]),
                             float(re[key]['base' if bp == 7 else 'stress']))
        panel[bp] = rows
    return panel


def portfolios():
    out = [(n, (i,)) for i, n in enumerate(NAMES)]
    out += [(NAMES[i] + '+' + NAMES[j], (i, j)) for i, j in itertools.combinations(range(4), 2)]
    return out


def main():
    panel = load()
    net, dd = [], []
    for bp in (7, 21):
        for name, idx in portfolios():
            for y in YEARS:
                keys = sorted(k for k in panel[bp] if k[:4] == str(y))[:47][26:]
                assert len(keys) == 21
                rets = [tuple(panel[bp][k][i] for i in idx) for k in keys]
                n, d, _ = run(rets, [1 / len(idx)] * len(idx), COST[bp])
                net.append(dict(bp=bp, portfolio=name, year=y, net=round(n, 4)))
                dd.append(dict(bp=bp, portfolio=name, year=y, weekly_dd=round(d, 6)))
    for f, rows in (('netto.csv', net), ('drawdown.csv', dd)):
        with open(HERE / f, 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

if __name__ == '__main__':
    main()
