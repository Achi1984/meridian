"""Unabhängige Prüfung von Top-k-Stress und zirkulärem Block-Bootstrap (#2329).

Nur Standardbibliothek, nur synthetische Eingaben. Wochenwert None = Lücke.
"""
import random


def present(weeks):
    return [w for w in weeks if w is not None]


def coverage(weeks):
    return len(present(weeks)) / len(weeks) if weeks else 0.0


def top_k_stress(weeks, k=5, extra_cost_per_week=0.0):
    """Anteil der Top-k am positiven PnL und Mittelwert ohne Top-k.

    Lücken zählen nicht als Woche. extra_cost_per_week wird von jeder
    vorhandenen Woche abgezogen (Kostenstress) und vor dem Ranking angewandt.
    """
    vals = sorted((w - extra_cost_per_week for w in present(weeks)), reverse=True)
    if not vals:
        return {"n": 0, "share_top_k": None, "mean_all": None, "mean_ex_top_k": None}
    pos = sum(v for v in vals if v > 0)
    top = sum(v for v in vals[:k] if v > 0)
    rest = vals[k:]
    return {
        "n": len(vals),
        "share_top_k": top / pos if pos > 0 else None,
        "mean_all": sum(vals) / len(vals),
        "mean_ex_top_k": sum(rest) / len(rest) if rest else None,
    }


def circular_block_bootstrap(weeks, block=4, n_boot=10000, seed=2329, alpha=0.05):
    """Zirkulärer Block-Bootstrap des mittleren Wochen-PnL auf der Kalenderachse.

    Blöcke werden aus aufeinanderfolgenden Kalenderwochen gezogen, damit
    Autokorrelation erhalten bleibt. Lücken bleiben Lücken; der Mittelwert einer
    Ziehung läuft nur über vorhandene Wochen. Ziehungen ohne Daten entfallen.
    """
    n = len(weeks)
    if n == 0 or not present(weeks):
        return None
    rng = random.Random(seed)
    nblocks = -(-n // block)
    means = []
    for _ in range(n_boot):
        s = c = 0
        for _ in range(nblocks):
            start = rng.randrange(n)
            for j in range(block):
                v = weeks[(start + j) % n]
                if v is not None:
                    s += v
                    c += 1
        if c:
            means.append(s / c)
    means.sort()
    lo = means[int(alpha / 2 * (len(means) - 1))]
    hi = means[int((1 - alpha / 2) * (len(means) - 1))]
    return {"lo": lo, "hi": hi, "mean": sum(present(weeks)) / len(present(weeks))}


def weekly_from_trades(trades, n_weeks):
    """Verteilt Trades (start, ende, pnl; Wochen inklusive) gleichmäßig auf ihre Wochen.

    Überlappende Trades summieren sich je Woche; die Gesamtsumme bleibt exakt
    die Summe der Trade-PnL (keine Doppelzählung).
    """
    out = [0.0] * n_weeks
    for start, end, pnl in trades:
        span = end - start + 1
        for w in range(start, end + 1):
            out[w] += pnl / span
    return out


def top_trades_share(trades, k=5):
    """Konzentration auf Trade-Ebene, unabhängig von der Wochenverteilung."""
    pnls = sorted((t[2] for t in trades), reverse=True)
    pos = sum(p for p in pnls if p > 0)
    return sum(p for p in pnls[:k] if p > 0) / pos if pos > 0 else None


def robust(blocks, cost_per_week, k=5):
    """Kriterium aus #2329: Untergrenze > 0, jeder Block > 0, doppelte Kosten ohne Top-k > 0."""
    allw = [w for b in blocks for w in b]
    ci = circular_block_bootstrap([w - cost_per_week if w is not None else None for w in allw])
    ok_ci = ci is not None and ci["lo"] > 0
    ok_blocks = all(top_k_stress(b, k, cost_per_week)["mean_all"] is not None
                    and top_k_stress(b, k, cost_per_week)["mean_all"] > 0 for b in blocks)
    s = top_k_stress(allw, k, 2 * cost_per_week)
    ok_ex = s["mean_ex_top_k"] is not None and s["mean_ex_top_k"] > 0
    return ok_ci and ok_blocks and ok_ex
