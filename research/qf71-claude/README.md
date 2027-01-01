# QF75–79 · Synthetische Referenz (Auftrag #3353)

`qf75_reference.py` prüft ohne externe Daten: Frische (Alter 0…300000 ms inklusive, Zukunft abgelehnt), UTC-Minutengrenzen, Vollständigkeit der Woche (10.080 gepaarte Minuten, getrennte Ketten ALGO120/ALGO240/WLD, keine Ersetzung fehlender Minuten) und belegbare Verlustschwelle (nur mit frischen Marken, keine künstliche Glattstellung, keine Margin-Aussage aus Bruttonominal).

Test: `cd research/qf71-claude && PYTHONPATH=. python3 -m unittest test_qf75_reference`

Nicht enthalten: Beobachter, Orders, Paperbots, iOS (QF80).
