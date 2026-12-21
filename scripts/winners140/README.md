# V12.137–140 · Winners

[Dashboard](https://github.com/Achi1984/meridian/blob/v12-winners140/Dashboard.md) · [Daten](https://github.com/Achi1984/meridian/blob/v12-winners140/report.json)

Der Workflow winners140.yml liest 21 V12- und vier MR-Konten, das bestätigte
V12.126-Barometer und das Ablehnungsarchiv des Maker-Kontos. Ein separater
V12.136-Beobachter speichert eigene Entscheidungen für 90 Tage. Alle 15 Minuten
ist ein Lauf geplant. Verspätungen und Lücken können Auswertungen verhindern.
Rohbelege liegen 30 Tage als Actions-Artefakt vor. Nur der Zweig v12-winners140
erhält Berichte und den Zustand der Beobachtung. STOP auf diesem Zweig pausiert
den Beobachter. Kein Handel, keine Bot-Umschaltung, keine Änderung an Konten.

## Auswertung

* V12.137 prüft die Git-Blobs und nutzt die Kontodefinitionen aus V12.133.
  Kontowert minus Startkapital beinhaltet offene Bewertungen. Bei MR wird
  jeder Trade über Richtung, Menge, Geld-/Briefkurs, beidseitige Kosten
  (je 8 Basispunkte einschließlich Slippage) und signiertes Funding geprüft.
  Funding ist bei MR als Zufluss positiv, bei Maker als Zahlung positiv.
  Die Stressrechnung erhöht nur Handelskosten. Fehlende Stresswerte, Datenlücken
  und gesperrte Konten bleiben sichtbar. Keine Summe über konkurrierende Konten.
* V12.138 zählt historische Ablehnungen getrennt. Nur für unabhängig beobachtete
  marketable-Ablehnungen mit modellierter Ausführung und belegtem Ausstieg
  zeigt der Bericht positive Alternativen und vermiedene Verluste gegenüber
  Auslassen. Andere Filter bleiben bindend. Kein Gleichsetzen anhand von Coin
  und Zeit. Ohne bewertete Ausführungen bleibt die Differenz unbekannt.
* V12.139 zeigt für bestätigte Bärenphasen MR09 und für Bullenphasen V12.128.
  V12.127 bleibt als Mischkonto separat. Gewählte Anzeigegrenzen sind 30
  Abschlüsse, positiver realisierter und gesamter Nettogewinn, positives
  Stressergebnis sowie weniger als 15 % maximaler Rückgang. Diese Grenzen
  sind keine statistische Bestätigung. Kein Ranking verschiedener Laufzeiten.
* V12.140 verlinkt Konten und zeigt getrennte Tabellen für Paper und Forward.
  Die Daten werden nacheinander erfasst. report.json enthält Zeiten, Warnungen
  und Quellkennungen. Ein aktueller Datenstand belegt keinen Dauerbetrieb.

## Offline

    python3 -m unittest discover -s scripts/winners140
    python3 -m unittest discover -s scripts/maker136
    python3 scripts/winners140/board.py

board.py liest inputs.json mit bundle (V12.133-Format für alle 25 Zweige
plus v12-market126/barometer.json unter dem Schlüssel v12-market126) und
events (Liste der V12.103-Blockereignisse). Optional result/maker136.json.
Schreibt nur unter result/. Für den automatischen Abruf nutzt collect.py
die GitHub CLI mit Leserechten und einen lokalen Checkout des Originalarchivs
unter original/. Die PR-Probe veröffentlicht keinen Kontostand.
