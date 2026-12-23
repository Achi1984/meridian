"""Unabhängige Referenz für die OI-Änderung vor der geplanten Squeeze-Ausführung (M13.23, #2355).

Nur Standardbibliothek, nur Offline-Rechnung.
Zeitachse: ganzzahlige Minuten seit Einstieg. Entscheidung nach Ende der Minute i
bei i+1, Ausführung bei i+2 (exit_minute). Neuer Wert: letztes durch 5 teilbare
Raster <= exit_minute-1-5, alter Wert: genau 15 Minuten davor.
Keine Rückwärtssuche, kein Auffüllen.
"""
import math


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def change(points, exit_minute):
    """Prozentuale OI-Änderung 100*(neu/alt-1) oder None bei unvollständigen/ungültigen Daten."""
    if not _is_int(exit_minute) or not isinstance(points, dict):
        return None
    for t, v in points.items():
        if not _is_int(t) or t < 0:
            return None
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return None
        if not math.isfinite(v) or v <= 0:
            return None
    limit = exit_minute - 1 - 5
    if limit < 0:
        return None
    t_new = limit - (limit % 5)
    t_old = t_new - 15
    if t_old < 0 or t_new not in points or t_old not in points:
        return None
    return 100 * (points[t_new] / points[t_old] - 1)
