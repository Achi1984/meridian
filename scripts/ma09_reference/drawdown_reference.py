"""MA09: Offline-Referenz für Drawdown vor und nach Funding.

Reine Standardbibliothek, keine Kontoverbindung, kein Netzwerk. Siehe README.md.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

HOUR = timedelta(hours=1)


class Gesperrt(Exception):
    """Eingabe unzulässig, es wird kein Ergebnis geliefert."""


def _ts(value, what):
    if not isinstance(value, str):
        raise Gesperrt(f"{what}: Zeitstempel muss Text sein")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise Gesperrt(f"{what}: Zeitstempel ungültig: {value!r}")
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
        raise Gesperrt(f"{what}: Zeitstempel muss UTC sein: {value!r}")
    if dt.minute or dt.second or dt.microsecond:
        raise Gesperrt(f"{what}: Zeitstempel nicht auf voller Stunde: {value!r}")
    return dt.astimezone(timezone.utc)


def _num(value, what):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise Gesperrt(f"{what}: Zahl als Text oder ganze Zahl angeben")
    try:
        d = Decimal(value)
    except InvalidOperation:
        raise Gesperrt(f"{what}: keine Zahl: {value!r}")
    if not d.is_finite():
        raise Gesperrt(f"{what}: keine endliche Zahl")
    return d


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _drawdown(series):
    """series: Liste (zeit, wert), lückenlos. Gibt (prozent, hoch, tief) zurück.

    Bei gleichem Höchststand zählt der früheste, bei gleichem Rückgang der
    früheste Tiefpunkt. Ohne Rückgang: 0 mit Hoch = Tief = erster Zeitpunkt.
    """
    peak_t, peak_v = series[0]
    best = (Decimal(0), series[0][0], series[0][0])
    for t, v in series:
        if v > peak_v:
            peak_t, peak_v = t, v
        dd = (peak_v - v) / peak_v * 100
        if dd > best[0]:
            best = (dd, peak_t, t)
    return best


def evaluate(account, equity_rows, funding_events):
    """Berechnet Eigenkapital nach Funding und Drawdown vor/nach Funding.

    equity_rows: [{"account", "ts", "equity_before_funding"}]
    funding_events: [{"id", "account", "ts", "amount"}]  (amount signiert,
    positiv = Gutschrift, negativ = Belastung)
    Wirft Gesperrt bei jeder Unstimmigkeit.
    """
    if not isinstance(account, str) or not account:
        raise Gesperrt("Konto fehlt")
    rows = {}
    for r in equity_rows:
        if r.get("account") != account:
            raise Gesperrt(f"Eigenkapitalzeile für falsches Konto: {r.get('account')!r}")
        t = _ts(r.get("ts"), "Eigenkapital")
        if t in rows:
            raise Gesperrt(f"Doppelte Eigenkapitalzeile: {_iso(t)}")
        v = _num(r.get("equity_before_funding"), "Eigenkapital")
        if v <= 0:
            raise Gesperrt(f"Eigenkapital nicht positiv: {_iso(t)}")
        rows[t] = v
    if len(rows) < 2:
        raise Gesperrt("Historie fehlt oder zu kurz (mindestens 2 Stunden)")
    times = sorted(rows)
    for a, b in zip(times, times[1:]):
        if b - a != HOUR:
            raise Gesperrt(f"Lücke zwischen {_iso(a)} und {_iso(b)}")

    seen = set()
    per_hour = {}
    for e in funding_events:
        if e.get("account") != account:
            raise Gesperrt(f"Funding für falsches Konto: {e.get('account')!r}")
        eid = e.get("id")
        if not isinstance(eid, str) or not eid:
            raise Gesperrt("Funding ohne ID")
        if eid in seen:
            raise Gesperrt(f"Doppelbuchung, ID mehrfach: {eid}")
        seen.add(eid)
        t = _ts(e.get("ts"), f"Funding {eid}")
        if t not in rows:
            raise Gesperrt(f"Funding {eid} außerhalb der Historie: {_iso(t)}")
        per_hour[t] = per_hour.get(t, Decimal(0)) + _num(e.get("amount"), f"Funding {eid}")

    before, after, cum = [], [], Decimal(0)
    for t in times:
        # Funding zum Zeitpunkt t wirkt bereits im Wert von t (inklusive).
        cum += per_hour.get(t, Decimal(0))
        before.append((t, rows[t]))
        v = rows[t] + cum
        if v <= 0:
            raise Gesperrt(f"Eigenkapital nach Funding nicht positiv: {_iso(t)}")
        after.append((t, v))

    out = {"status": "ok", "account": account, "funding_total": str(cum),
           "equity_after_funding": [{"ts": _iso(t), "equity": str(v)} for t, v in after]}
    for key, series in (("before", before), ("after", after)):
        dd, p, tr = _drawdown(series)
        out[f"max_drawdown_pct_{key}"] = str(dd)
        out[f"peak_ts_{key}"] = _iso(p)
        out[f"trough_ts_{key}"] = _iso(tr)
    return out


def evaluate_or_block(account, equity_rows, funding_events):
    try:
        return evaluate(account, equity_rows, funding_events)
    except Gesperrt as exc:
        return {"status": "gesperrt", "grund": str(exc)}


def main(argv):
    if len(argv) != 2:
        print("Aufruf: python drawdown_reference.py eingabe.json", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        d = json.load(fh)
    res = evaluate_or_block(d.get("account"), d.get("equity_rows", []), d.get("funding_events", []))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
