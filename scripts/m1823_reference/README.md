# M18.23 Referenzrechnung

Unabhängige Python-Referenz (`reference.py`) für Signal Z > 0, Hedge-Nettorendite und Holm über 320 Tests.
Test: `python -m unittest discover -s scripts/m1823_reference`.

Grenzen: nur handgerechnete Formeltests, keine Rohdaten, keine Datenzugriffe, keine Bestätigung von
Rohdatenergebnissen. Annahmen: Brutto = 1 + |beta| bei Alt-Nominal 1; Anker-Gebühr wirkt richtungsunabhängig
als Abzug, Funding kehrt beim Short-Anker das Vorzeichen um.
