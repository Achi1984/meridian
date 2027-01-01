"""TTF61 Breitenreferenz: BTC-7d positiv, aber weniger positive Alts als zuvor.

Reine stdlib-Referenz. Eingabe: zwei historische Ranglisten (alt, neu), je eine
Liste von Eintraegen {"id": str, "rank": int, "change_7d": float}.
"""
import math

N = 100
BTC = "bitcoin"


class RankingError(ValueError):
    pass


def validate(entries, n=N, btc=BTC):
    """Prueft eine Rangliste strikt und gibt {id: change_7d} zurueck."""
    ids, ranks, out = set(), {}, {}
    for e in entries:
        i, r, c = e["id"], e["rank"], e["change_7d"]
        if isinstance(r, bool) or not isinstance(r, int):
            raise RankingError(f"Rang kein int: {r!r}")
        if not 1 <= r <= n:
            raise RankingError(f"Rang ausserhalb 1-{n}: {r}")
        if i in ids:
            raise RankingError(f"doppelte ID: {i}")
        if r in ranks:
            raise RankingError(f"Gleichstand auf Rang {r}: {ranks[r]}, {i}")
        if isinstance(c, bool) or not isinstance(c, (int, float)) or not math.isfinite(c):
            raise RankingError(f"ungueltiger 7d-Wert fuer {i}: {c!r}")
        ids.add(i)
        ranks[r] = i
        out[i] = c
    missing = [r for r in range(1, n + 1) if r not in ranks]
    if missing:
        raise RankingError(f"Luecken bei Raengen: {missing}")
    if ranks[1] != btc:
        raise RankingError(f"Rang 1 ist {ranks[1]}, nicht {btc}")
    return out


def positive_alts(changes, btc=BTC):
    return sum(1 for i, c in changes.items() if i != btc and c > 0)


def divergence(old, new, n=N, btc=BTC):
    """True, wenn BTC-7d (neu) > 0 und die Zahl positiver Alt-7d gegenueber alt sinkt.

    Strikt: gleiche Anzahl gilt nicht als sinkend; BTC-7d == 0 nicht als positiv.
    """
    a, b = validate(old, n, btc), validate(new, n, btc)
    if set(a) != set(b):
        raise RankingError("ID-Mengen der beiden Ranglisten unterscheiden sich")
    return b[btc] > 0 and positive_alts(b, btc) < positive_alts(a, btc)
