"""TTF271 · Unabhängige Referenz: gerichtete BTC-Trendeffizienz über 14 Tage.

Eingabe: genau 15 Tagesschlusskurse (älteste zuerst) = 14 Änderungen.
Effizienz = Nettoänderung / Summe der absoluten Änderungen, bei Stillstand 0.
Wertebereich [-1, 1]. Nur Standardbibliothek, keine externen Daten.
"""
import math

FENSTER = 14
ANZAHL_KURSE = FENSTER + 1


def trendeffizienz(schluesse):
    """Gibt die gerichtete Effizienz als float zurück; ValueError bei ungültigen Daten."""
    try:
        kurse = list(schluesse)
    except TypeError:
        raise ValueError("Schlusskurse müssen eine Folge sein") from None
    if len(kurse) != ANZAHL_KURSE:
        raise ValueError(f"Genau {ANZAHL_KURSE} Schlusskurse erforderlich, erhalten {len(kurse)}")
    for k in kurse:
        if isinstance(k, bool) or not isinstance(k, (int, float)):
            raise ValueError(f"Ungültiger Kurstyp: {k!r}")
        if not math.isfinite(k) or k <= 0:
            raise ValueError(f"Ungültiger Kurs: {k!r}")
    netto = kurse[-1] - kurse[0]
    summe = math.fsum(abs(b - a) for a, b in zip(kurse, kurse[1:]))
    if summe == 0:
        return 0.0
    return netto / summe
