"""Unabhängige Referenz M18 (Gegenprüfung zu Issue #2544).

Reine Standardbibliothek, keine Anbindung an Betrieb, Daten oder Konten.
Fehlende Werte sind immer None und werden nie mit null aufgefüllt.
"""
import math
import random
import statistics
from datetime import datetime, timedelta, timezone

DAY = timedelta(days=1)
FUNDING_MAX_AGE = timedelta(hours=8)
HOLM_FAMILY = 48
STOP_DATE_UTC = datetime(2027, 1, 1, tzinfo=timezone.utc)


# --- Zeitverfügbarkeit -------------------------------------------------------
def cutoff(d):
    """Entscheidungszeit D (00 UTC) -> letzter nutzbarer Zeitpunkt D-1 00 UTC."""
    if d.tzinfo is None or d.utcoffset() != timedelta(0):
        raise ValueError("D muss UTC-aware sein")
    if d != d.replace(hour=0, minute=0, second=0, microsecond=0):
        raise ValueError("D muss 00:00 UTC sein")
    return d - DAY


def is_available(stamp, d):
    """Ein Wert ist nutzbar, wenn sein Zeitpunkt (Ende der Messung) <= D-1 00 UTC."""
    return stamp <= cutoff(d)


def date_allowed(now):
    """Ab 2027 (UTC) keine Daten mehr. Aufrufer prüft zusätzlich Europe/Vienna."""
    return now < STOP_DATE_UTC


def last_funding(d, payments):
    """payments: Liste (zeit, rate). Letzte Zahlung <= D-1 00 UTC, höchstens 8h alt."""
    c = cutoff(d)
    ok = [(t, r) for t, r in payments if t <= c and r is not None]
    if not ok:
        return None
    t, r = max(ok, key=lambda x: x[0])
    return r if c - t <= FUNDING_MAX_AGE else None


def oi_change(d, oi):
    """oi: dict zeit -> Kontrakte. Veränderung 24h bis D-1 00 UTC; beide Punkte nötig."""
    c = cutoff(d)
    a, b = oi.get(c), oi.get(c - DAY)
    if a is None or b is None:
        return None
    return a - b


# --- Merkmale ----------------------------------------------------------------
def breadth(returns):
    """B: Anteil positiver 24h-Renditen; None-Werte zählen weder im Zähler noch Nenner."""
    vals = [r for r in returns if r is not None]
    if not vals:
        return None
    return sum(1 for r in vals if r > 0) / len(vals)


def volume_ratio(volumes):
    """volumes: 21 Werte, letzter = letzter abgeschlossener Tag, davor 20 Vortage.
    Quotient = letzter / Mittel der 20 Vortage. Unvollständig oder Mittel<=0 -> None."""
    if volumes is None or len(volumes) != 21 or any(v is None for v in volumes):
        return None
    mean = sum(volumes[:20]) / 20
    return volumes[20] / mean if mean > 0 else None


def median_volume_ratio(per_coin):
    """V: Median der Coin-Quotienten (nur gültige)."""
    q = [x for x in (volume_ratio(v) for v in per_coin) if x is not None]
    return statistics.median(q) if q else None


def alt_share_change(today, yesterday, alts):
    """R: Änderung des Alt-Anteils am USDT-Umsatz, gleicher Tageskorb.
    today/yesterday: dict Symbol->Umsatz inkl. BTC und ETH. Korb = Symbole mit gültigem
    Wert an beiden Tagen. Nenner enthält BTC/ETH; Alts = Korb ∩ alts."""
    basket = [s for s in today
              if today[s] is not None and yesterday.get(s) is not None]
    if not basket:
        return None

    def share(day):
        tot = sum(day[s] for s in basket)
        if tot <= 0:
            return None
        return sum(day[s] for s in basket if s in alts) / tot

    a, b = share(today), share(yesterday)
    return None if a is None or b is None else a - b


# --- Regeln ------------------------------------------------------------------
def _sign(x):
    return (x > 0) - (x < 0)


def long_rule(b, e, c, r):
    if None in (b, e, c, r):
        return False
    return b > 0.5 and e > c and r > 0


def short_rule(b, e, c, r):
    if None in (b, e, c, r):
        return False
    return b < 0.5 and e < c and r < 0


def pause_rule(v, c, e):
    """Pause (beide Seiten) bei V>1 und strikt gegenläufigen Vorzeichen; Null zählt nicht."""
    if None in (v, c, e):
        return False
    return v > 1 and _sign(c) * _sign(e) == -1


def indicator_flags(b, v, r, c, e, f, o):
    """Die acht positiven Indikatoren; fehlend -> None (weder zugelassen noch ausgelassen)."""
    def g(x, y):
        return None if x is None or y is None else x > y
    return {"B>50%": g(b, 0.5), "V>1": g(v, 1), "R>0": g(r, 0), "C>0": g(c, 0),
            "E>0": g(e, 0), "E>C": g(e, c), "F>0": g(f, 0), "O>0": g(o, 0)}


# --- Kontrast ----------------------------------------------------------------
def contrast(trades):
    """trades: Liste (flag, netto). flag True=zugelassen, False=ausgelassen, None=unbekannt
    (ausgeschlossen). Mittel zugelassen minus Mittel ausgelassen; eine leere Gruppe -> None."""
    a = [n for f, n in trades if f is True]
    o = [n for f, n in trades if f is False]
    if not a or not o:
        return None
    return sum(a) / len(a) - sum(o) / len(o)


# --- Wochenblock-Bootstrap ---------------------------------------------------
def circular_block_indices(n, block, rng):
    """Zirkuläre Blöcke: ceil(n/block) Startpunkte gleichverteilt auf 0..n-1, Umbruch
    modulo n, auf n Positionen gekürzt. Leere Wochen bleiben Elemente (keine Streichung)."""
    if n <= 0:
        raise ValueError("keine Wochen")
    out = []
    for _ in range(math.ceil(n / block)):
        s = rng.randrange(n)
        out.extend((s + k) % n for k in range(block))
    return out[:n]


def block_bootstrap_p(weeks, stat, draws=100_000, block=4, seed=0):
    """weeks: Liste je Kalenderwoche (auch leer). stat(list_of_weeks)->float|None.
    Zweiseitig zentriert: p=(1+#{|T*-T|>=|T|})/(m+1) mit T* um beobachtetes T zentriert
    (T* - T entspricht Zentrierung auf den Plug-in-Wert). Ungültige Ziehungen entfallen.
    Ist T nicht definiert, ist p None (Aufrufer setzt in Holm p=1)."""
    t = stat(weeks)
    if t is None:
        return None
    rng = random.Random(seed)
    n, hits, valid = len(weeks), 0, 0
    for _ in range(draws):
        s = stat([weeks[i] for i in circular_block_indices(n, block, rng)])
        if s is None:
            continue
        valid += 1
        if abs(s - t) >= abs(t) - 1e-12:
            hits += 1
    return (1 + hits) / (valid + 1)


# --- Holm --------------------------------------------------------------------
def holm(pvalues, family=HOLM_FAMILY):
    """pvalues: dict Name->p oder None. Fehlende Tests werden als p=1 ergänzt, bis
    die Familie `family` Tests hat. Rückgabe: dict Name->angepasstes p (nur gegebene Namen)."""
    if len(pvalues) > family:
        raise ValueError("mehr Tests als Familiengröße")
    items = [(1.0 if p is None else p, k) for k, p in pvalues.items()]
    items += [(1.0, ("__fehlt__", i)) for i in range(family - len(items))]
    items.sort(key=lambda x: (x[0], str(x[1])))
    adj, run = {}, 0.0
    for i, (p, k) in enumerate(items):
        run = max(run, min(1.0, (family - i) * p))
        adj[k] = run
    return {k: adj[k] for k in pvalues}


# --- Robustheit --------------------------------------------------------------
def robustness(trades, cost_factor=2.0, drop_weeks=5, drop_trades=10,
               doubled=False, weeks_off=False, trades_off=False):
    """trades: Liste dicts {week, net, cost}. Reihenfolge: Kosten ×cost_factor (netto
    = net - (factor-1)*cost), dann beste `drop_weeks` positive Wochen (nach Wochen-PnL
    der aktuellen Nettowerte), dann beste `drop_trades` positive Trades. Rückgabe: Liste Netto."""
    cur = [dict(t) for t in trades]
    if doubled:
        for t in cur:
            t["net"] -= (cost_factor - 1) * t["cost"]
    if weeks_off:
        wk = {}
        for t in cur:
            wk[t["week"]] = wk.get(t["week"], 0.0) + t["net"]
        best = sorted((w for w, v in wk.items() if v > 0), key=lambda w: (-wk[w], w))
        gone = set(best[:drop_weeks])
        cur = [t for t in cur if t["week"] not in gone]
    if trades_off:
        pos = sorted((i for i, t in enumerate(cur) if t["net"] > 0),
                     key=lambda i: (-cur[i]["net"], i))
        gone = set(pos[:drop_trades])
        cur = [t for i, t in enumerate(cur) if i not in gone]
    return [t["net"] for t in cur]
