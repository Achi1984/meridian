"""Offline-Gegenrechnung PT01/PT02 (nur synthetische Daten, keine Abfrage, keine Order)."""
from dataclasses import dataclass
from typing import Optional

FACTORS = ("BOS", "F1", "F2", "F3", "F4")


@dataclass(frozen=True)
class Opp:
    """Gelegenheit im identischen Signaluniversum. Faktoren: True/False/None (None = fehlt).
    net = Ergebnis nach Kosten in R bei fixem Risiko 1R; None = keine Ausfuehrung/fehlt."""
    id: str
    t: int
    f: tuple
    net: Optional[float]
    cluster: Optional[str] = None


def pt01(o):  # Pflicht-BOS, mindestens 4 von 5; fehlender Faktor zaehlt als nicht erfuellt
    return o.f[0] is True and sum(x is True for x in o.f) >= 4


def pt02(o, drop):  # Faktor drop (1..4) weg; Pflicht-BOS, mindestens 3 von 4
    fs = [x for i, x in enumerate(o.f) if i != drop]
    return fs[0] is True and sum(x is True for x in fs) >= 3


def baseline(o):
    return o.f[0] is True


def cluster_cap(sel):
    """Gleiches Risikobudget fuer alle Regeln: je Cluster hoechstens 1 Trade, frueheste t, dann id
    (nie nach Ergebnis sortiert)."""
    seen, out = set(), []
    for o in sorted(sel, key=lambda o: (o.t, o.id)):
        if o.cluster is not None:
            if o.cluster in seen:
                continue
            seen.add(o.cluster)
        out.append(o)
    return out


def evaluate(universe, rule, cap=False):
    base = [o for o in universe if baseline(o)]
    sel = [o for o in universe if rule(o)]
    if cap:
        base, sel = cluster_cap(base), cluster_cap(sel)
    sid = {o.id for o in sel}
    taken = [o for o in sel if o.net is not None]          # fehlende Ausfuehrung: kein Trade,
    avoided = [o for o in base if o.id not in sid]          # bleibt aber im Nenner
    av_x = [o for o in avoided if o.net is not None]
    bt = [o for o in base if o.net is not None]
    n = len(universe)
    tot = lambda xs: sum(o.net for o in xs)
    top5 = lambda xs: tot(xs) - sum(sorted((o.net for o in xs), reverse=True)[:5])
    return {
        "N": n, "base_trades": len(bt), "taken": len(taken), "avoided": len(av_x),
        "avoided_net": tot(av_x), "taken_net": tot(taken), "base_net": tot(bt),
        "net_per_opp": tot(taken) / n, "base_net_per_opp": tot(bt) / n,
        "net_per_trade": tot(taken) / len(taken) if taken else None,
        "base_net_per_trade": tot(bt) / len(bt) if bt else None,
        "delta_per_opp": (tot(taken) - tot(bt)) / n,  # = -avoided_net/N, da Kandidat Teilmenge
        "taken_ex_top5": top5(taken), "base_ex_top5": top5(bt),
        "missing_factor_excluded": sum(1 for o in av_x if None in o.f),
        # Anteil des Effekts, der nur durch Datenluecken entsteht (nicht als Filtergewinn werten)
        "avoided_net_missing": tot([o for o in av_x if None in o.f]),
    }
