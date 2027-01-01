# M18.22 unabhängige Referenz

Eigenständige Python-Referenz (`reference.py`) für `classify`, `measures`, `holm`. Test: `python -m unittest discover -s scripts/m1822_reference`.

Grenzen: Die Tests sind handgerechnet und prüfen nur die Formeln und Randfälle. Es wurden keine Rohdaten gelesen, daher ist keine Bestätigung der Ergebnisse aus #2559 oder #2558 behauptet. Auslegungen (Breite = Anteil steigender Altcoins, Welle bei ≤ 20 %, Einzelgewicht = Signal-gewichtet, Tagesgewicht = Tag-gewichtet, Tage ohne auswertbare Signale entfallen) stehen im Kopf von `reference.py`. „Korrelierte Gruppe“ ist nur ein Näherungswert, kein Beleg für einen Wirtschaftssektor.
