"""MQ10 Referenzimplementierung: gemeinsame Dauer zweier Spannenmengen.

Rein offline, nur synthetische Eingaben. Spannen sind [Start, Ende) in
ganzzahligen Millisekunden. Jede Liste wird zuerst zur Vereinigung
zusammengefasst (keine Doppelzählung), dann wird der Schnitt beider
Vereinigungen gemessen.

Festlegungen:
- Ungültig: kein Paar aus genau zwei int (bool zählt nicht), Start >= Ende.
  Leere Spannen (Start == Ende) werden bewusst abgelehnt, nicht ignoriert.
- Negative Zeitpunkte sind erlaubt (Offset zu beliebiger Epoche).
- Aneinanderstoßende Spannen [0,5) und [5,9) werden zu [0,9) vereinigt;
  wegen rechts offen entsteht dadurch keine Lücke und kein Überschuss.
- Eine leere Liste bedeutet "keine Daten": Ergebnis 0. Fehlende Daten sind
  damit von echter Nichtüberlappung nicht unterscheidbar; das muss der
  Aufrufer getrennt prüfen.
"""


def _validate(spans, name):
    out = []
    for i, sp in enumerate(spans):
        if not isinstance(sp, (tuple, list)) or len(sp) != 2:
            raise ValueError(f"{name}[{i}]: Paar (Start, Ende) erwartet")
        s, e = sp
        for v in (s, e):
            if isinstance(v, bool) or not isinstance(v, int):
                raise ValueError(f"{name}[{i}]: ganzzahlige Millisekunden erwartet")
        if s >= e:
            raise ValueError(f"{name}[{i}]: Start muss kleiner als Ende sein")
        out.append((s, e))
    return out


def union(spans):
    """Sortierte, disjunkte, nicht aneinanderstoßende Vereinigung."""
    merged = []
    for s, e in sorted(spans):
        if merged and s <= merged[-1][1]:
            if e > merged[-1][1]:
                merged[-1] = (merged[-1][0], e)
        else:
            merged.append((s, e))
    return merged


def overlap(a, b):
    """Gemeinsame Dauer der Vereinigungen von a und b in ms (int)."""
    ua = union(_validate(a, "a"))
    ub = union(_validate(b, "b"))
    i = j = total = 0
    while i < len(ua) and j < len(ub):
        lo = max(ua[i][0], ub[j][0])
        hi = min(ua[i][1], ub[j][1])
        if hi > lo:
            total += hi - lo
        if ua[i][1] < ub[j][1]:
            i += 1
        else:
            j += 1
    return total
