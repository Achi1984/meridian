"""Unabhängige KKT-Prüfung für long only Kelly (nur stdlib).

Problem: max_w  mean_t log(1 + r_t . w)  mit  w_i >= 0,  sum(w) <= 1.
r_t ist der Vektor der Wochenrenditen in Woche t.

KKT mit Multiplikator lam >= 0 für sum(w) <= 1 und g = Gradient:
  g_i = lam        falls w_i > 0
  g_i <= lam       falls w_i = 0
  lam * (1 - sum(w)) = 0
lam wird aus dem Gradienten geschätzt (nicht vorgegeben).
"""
import math


def _validate(returns, weights):
    if not returns:
        raise ValueError("keine Renditen")
    n = len(weights)
    if n == 0:
        raise ValueError("keine Gewichte")
    for row in returns:
        if len(row) != n:
            raise ValueError("Zeilenlänge passt nicht zur Gewichtezahl")
        for x in row:
            if not math.isfinite(x):
                raise ValueError("nicht endliche Rendite")
    for w in weights:
        if not math.isfinite(w):
            raise ValueError("nicht endliches Gewicht")


def growth(returns, weights):
    """Mittleres log(1+r.w); -inf bei Ruin (1+r.w <= 0)."""
    _validate(returns, weights)
    total = 0.0
    for row in returns:
        base = 1.0 + math.fsum(r * w for r, w in zip(row, weights))
        if base <= 0.0:
            return -math.inf
        total += math.log(base)
    return total / len(returns)


def gradient(returns, weights):
    _validate(returns, weights)
    n = len(weights)
    acc = [[] for _ in range(n)]
    for row in returns:
        base = 1.0 + math.fsum(r * w for r, w in zip(row, weights))
        if base <= 0.0:
            raise ValueError("1+r.w <= 0: Gewichte nicht zulässig")
        for i, r in enumerate(row):
            acc[i].append(r / base)
    m = len(returns)
    return [math.fsum(a) / m for a in acc]


def check_kkt(returns, weights, tol=1e-8):
    """Liefert dict mit ok, Verletzungen und Multiplikator lam."""
    _validate(returns, weights)
    viol = {}
    if any(w < -tol for w in weights):
        viol["negatives_gewicht"] = min(weights)
    s = math.fsum(weights)
    if s > 1.0 + tol:
        viol["summe_ueber_1"] = s
    if viol:
        return {"ok": False, "lam": None, "gradient": None, "verletzungen": viol}
    g = gradient(returns, weights)
    active = [i for i, w in enumerate(weights) if w > tol]
    slack = 1.0 - s
    if active:
        lam = math.fsum(g[i] for i in active) / len(active)
    else:
        lam = max(max(g), 0.0)
    if slack > tol:
        # Summenrestriktion inaktiv: lam muss 0 sein
        if abs(lam) > tol:
            viol["summe_nicht_bindend_lam_ungleich_0"] = lam
        lam = 0.0
    if lam < -tol:
        viol["lam_negativ"] = lam
    for i in active:
        if abs(g[i] - lam) > tol:
            viol["aktiv_%d" % i] = g[i] - lam
    for i, w in enumerate(weights):
        if w <= tol and g[i] - lam > tol:
            viol["inaktiv_%d" % i] = g[i] - lam
    return {"ok": not viol, "lam": lam, "gradient": g, "verletzungen": viol}
