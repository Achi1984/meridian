"""M18.27 Referenzimplementierung (nur Standardbibliothek, isolierter Entwurf)."""


def _net(prices, funding, j, amt, fee):
    """Short-Netto je Zeitpunkt k; ab j Mittel aus Wert bei k und Wert bei j."""
    raw = [amt * (1 - p + f - fee * (1 + p)) for p, f in zip(prices, funding)]
    if 0 <= j < len(raw):
        vj = raw[j]
        return [v if k < j else (v + vj) / 2 for k, v in enumerate(raw)]
    return raw


def path(prices, funding, j, amt, fee):
    n = len(prices)
    if n == 0 or n != len(funding):
        raise ValueError("prices und funding müssen gleich lang und nicht leer sein")
    lo = min(prices)
    first_min = prices.index(lo)
    below = sum(1 for p in prices[:-1] if p < 1)
    run_min = prices[0]
    recovery = 0.0
    for p in prices:
        run_min = min(run_min, p)
        recovery = max(recovery, p - run_min)
    net = _net(prices, funding, j, amt, fee)
    final = net[-1]
    giveback = max(0.0, max(net)) - final
    return [1 - lo, first_min / 60, below / 60, max(prices) - 1,
            recovery, giveback, final]


def holm(p):
    """Holm-Bonferroni-angepasste p-Werte in Eingabereihenfolge."""
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    adj = [0.0] * m
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * p[i]))
        adj[i] = run
    return adj
