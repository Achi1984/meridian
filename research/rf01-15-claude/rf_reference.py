"""Isolierte Referenzfunktionen RF01-RF05, RF15 (nur stdlib, nur synthetische Daten).

Keine Parameteroptimierung, kein historischer PnL. Zeiten sind UTC-aware datetimes
oder epoch-Sekunden (int/float); innerhalb eines Aufrufs nicht mischen.
Daten ab 2027-01-01 UTC werden abgelehnt (Fail-closed).
"""
from datetime import datetime, timezone
from decimal import Decimal

PASS, WARN, KILL, UNAVAILABLE = "PASS", "WARN", "KILL", "UNAVAILABLE"
CUTOFF = datetime(2027, 1, 1, tzinfo=timezone.utc)


def _ts(x):
    if x is None or isinstance(x, bool):
        return None
    if isinstance(x, datetime):
        return x if x.tzinfo else None  # naive Zeit gilt als unbrauchbar
    if isinstance(x, (int, float)):
        return datetime.fromtimestamp(x, tz=timezone.utc)
    return None


def _num(x):
    """Endliche Zahl als Decimal oder None."""
    if x is None or isinstance(x, bool):
        return None
    try:
        d = Decimal(str(x))
    except Exception:
        return None
    return d if d.is_finite() else None


def _in_scope(t):
    return t is not None and t < CUTOFF


def unlock_candidates(events, decision_time, supply_at, min_fraction):
    """Zeitpunktgerechte Unlock-Kandidaten.

    events: Liste von dicts {asset, announced_at, unlock_at, amount}.
    supply_at: Funktion (asset, zeit) -> damals umlaufender Bestand oder None.
    Rückgabe: (status, kandidaten, nicht_verfuegbar). Kandidat nur wenn
    announced_at <= decision_time < unlock_at und Betrag/Bestand >= min_fraction.
    Fehlende/ungültige Werte -> Eintrag in nicht_verfuegbar; ohne jede
    Auswertbarkeit status UNAVAILABLE.
    """
    dt = _ts(decision_time)
    thr = _num(min_fraction)
    if not _in_scope(dt) or thr is None:
        return UNAVAILABLE, [], []
    cands, bad = [], []
    for ev in events:
        a, u = _ts(ev.get("announced_at")), _ts(ev.get("unlock_at"))
        amt = _num(ev.get("amount"))
        if a is None or u is None or amt is None or amt < 0 or not _in_scope(u):
            bad.append(ev)
            continue
        if a > dt or u <= dt:  # Zukunftswissen bzw. schon vorbei
            continue
        supply = _num(supply_at(ev.get("asset"), dt))  # Bestand zum Entscheidungszeitpunkt
        if supply is None or supply <= 0:
            bad.append(ev)
            continue
        frac = amt / supply
        if frac >= thr:
            cands.append({**ev, "fraction": frac})
    if not cands and bad:
        return UNAVAILABLE, [], bad
    return (PASS if cands else WARN), cands, bad


def funding_cashflow(side, notional, rate):
    """Cashflow aus Sicht des Halters: Long zahlt positives Funding, Short erhält es.
    Positiver Rückgabewert = Einnahme."""
    n, r = _num(notional), _num(rate)
    if n is None or r is None or n < 0 or side not in ("long", "short"):
        return None
    pay = n * r
    return -pay if side == "long" else pay


def settle_funding(side, position_changes, settlements, start, end):
    """Funding je tatsächlichem Settlement.

    position_changes: [(zeit, notional_signed_abs)] -> hier (zeit, notional) ab dieser
    Zeit gültig (0 = flach), sortiert. settlements: [{time, rate}]. Gezählt werden
    Settlements mit start < time <= end; Notional ist das zum Settlement-Zeitpunkt
    bereits bekannte (letzte Änderung mit zeit <= settlement.time). Kein Zukunftswissen.
    Rückgabe Decimal oder None bei fehlenden/ungültigen Werten.
    """
    s, e = _ts(start), _ts(end)
    if not (_in_scope(s) and _in_scope(e)) or s > e:
        return None
    changes = []
    for t, n in position_changes:
        t, n = _ts(t), _num(n)
        if t is None or n is None:
            return None
        changes.append((t, n))
    changes.sort(key=lambda c: c[0])
    total = Decimal(0)
    for st in settlements:
        t, r = _ts(st.get("time")), _num(st.get("rate"))
        if t is None or not (s < t <= e):
            if t is None:
                return None
            continue
        if r is None:
            return None  # fehlende Rate bei relevantem Settlement
        notional = Decimal(0)
        for ct, cn in changes:
            if ct <= t:
                notional = cn
        cf = funding_cashflow(side, notional, r)
        if cf is None:
            return None
        total += cf
    return total


def net_break_even(win, loss, fee):
    """Netto-Break-even-Trefferquote p mit p*(win-fee) = (1-p)*(loss+fee).

    win, loss: positive Beträge; fee: Gebühr pro Trade, gleiche Einheit, >= 0.
    Rückgabe p oder None; None auch wenn netto kein Gewinn möglich (win <= fee).
    """
    w, l, f = _num(win), _num(loss), _num(fee)
    if w is None or l is None or f is None or w <= 0 or l <= 0 or f < 0:
        return None
    if w - f <= 0:
        return None
    return (l + f) / ((w - f) + (l + f))


def verdict(observed, break_even, warn_margin):
    """Fail-closed: fehlende Werte -> UNAVAILABLE; observed < break_even -> KILL;
    innerhalb warn_margin darüber -> WARN; sonst PASS."""
    o, b, m = _num(observed), _num(break_even), _num(warn_margin)
    if o is None or b is None or m is None or m < 0:
        return UNAVAILABLE
    if o < b:
        return KILL
    if o < b + m:
        return WARN
    return PASS
