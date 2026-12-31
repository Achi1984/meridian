"""Wochenstabilität QF145-149: Leave-one-week-out, Vorzeichen, Konzentration.

Eingabe: dict {UTC-Wochenstart (ISO-Datum, Montag) -> Wochenwert in USDT}.
Rein synthetisch, keine Daten, keine Orders, keine Optimierung.
"""
from datetime import date
from decimal import Decimal
from fractions import Fraction

MIN_WEEKS = 2  # eine Woche ist unzureichend: Weglassen ließe nichts übrig


def _val(v):
    if v is None or isinstance(v, bool) or not isinstance(v, (int, str, Decimal)):
        raise ValueError('fehlender oder ungültiger Wert')
    d = Decimal(v)
    if not d.is_finite():
        raise ValueError('fehlender oder ungültiger Wert')
    return d


def _sign(d):
    return (d > 0) - (d < 0)


def _weeks(weeks):
    out = {}
    for k, v in weeks.items():
        d = date.fromisoformat(k)
        if d.weekday() != 0:
            raise ValueError('Woche beginnt nicht am Montag (UTC)')
        out[k] = _val(v)
    if len(out) < MIN_WEEKS:
        return out, False
    ordered = sorted(date.fromisoformat(k) for k in out)
    for a, b in zip(ordered, ordered[1:]):
        if (b - a).days != 7:
            raise ValueError('fehlende Woche')  # Lücke sperrt
    return out, True


def stability(weeks):
    """Liefert status 'insufficient' oder 'ok' samt Auslassungen und Konzentration."""
    vals, enough = _weeks(weeks)
    if not enough:
        return dict(status='insufficient', weeks=len(vals))
    total = sum(vals.values())
    absum = sum(abs(v) for v in vals.values())
    conc = None if absum == 0 else Fraction(max(abs(v) for v in vals.values())) / Fraction(absum)
    loo = {}
    for k in sorted(vals):
        rest = total - vals[k]
        loo[k] = dict(total=rest, sign=_sign(rest), same_sign=_sign(rest) == _sign(total))
    return dict(status='ok', weeks=len(vals), total=total, sign=_sign(total),
                concentration=conc, leave_one_out=loo,
                all_same_sign=all(x['same_sign'] for x in loo.values()))
