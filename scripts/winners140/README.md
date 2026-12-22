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

## V12.141–145

Der Zusatzbericht läuft im vorhandenen Winners-Workflow. Die bisherige
Beobachtung kann auch bei Ausfall eines Zusatzmoduls publizieren. Die letzte
Portfoliodatei bleibt dabei bestehen. Ein fehlgeschlagener Abruf einzelner
Quellen begründet weder einen Gewinn noch einen Null-Trade.

* V12.141 vergleicht historische BTC-Entwicklungsläufe mit dem archivierten
  LS11-Referenzlauf. Kosten sind in den Nettowerten bereits enthalten.
  Entscheidungen mit fehlenden Merkmalen werden getrennt gezählt.
* V12.142 misst Einstiege und Lücken. Für inaktive Reversal-Konten fragt
  windows142.py öffentliche 15-Minuten-Kerzen und Funding ab. Je Markt wird
  nur die erste verfehlte Bedingung pro Fenster gezählt. Der Abgleich des
  gespeicherten Fingerabdrucks betrifft die letzten 97 Kerzen. Die Auswertung
  erfasst höchstens den letzten Tag und ersetzt kein Originalereignis.
* V12.143 zeigt vier BTC-Varianten und drei Top-100-Reihen separat. Ohne
  Funding-Beleg gibt es nur ein Teilergebnis. Ohne aktuelle Bewertung der
  gesamten offenen Position bleibt das Gesamtergebnis unbekannt.
* V12.144 verwendet die erfassten zehn Preisstufen beider Seiten von ETH,
  SOL und LTC für hypothetische 100- und 1.000-USDT-Rundreisen. Die Gebühren
  sind Modellannahmen und die einzelnen Buchstände keine Live-Angebote.
* V12.145 führt einen virtuellen Index ohne Orders in portfolio.json.
  1.000 USDT, drei gleiche Startanteile, keine Kreditaufnahme. Die erste
  Beobachtung je UTC-Tag wählt nach Stressgewinn geteilt durch Startkapital.
  Unterschiedliche Laufzeiten können diese Reihenfolge beeinflussen.
  Voraussetzungen sind 30 Abschlüsse, positiver realisierter, Gesamt- und
  Stressgewinn, unter 15 % maximaler Rückgang sowie ein aktueller, freier
  Paperstand ohne Sperre oder Signallücke. Phasenstrategien benötigen V12.139.
  Die sieben Vergleichskonten und Vorwärtstests bleiben separat.
  Erst ein neuer, weiterhin qualifizierter Stand ohne Position oder Order
  ab dem Auswahlzeitpunkt setzt die Basis. Anschließend zählen anteilige
  Änderungen der bereits kostenbereinigten Werte. Es werden keine Trades
  kopiert. Bei Lücken wird kein aktueller Indexwert behauptet. Ein Rückgang
  von 15 % sperrt weitere Aufnahmen. Offene Engagements bleiben bis zum
  nächsten erfassten leeren Kontostand im Index. Die Beobachtungsfrequenz
  begrenzt die Erkennung zwischenzeitlicher Positionswechsel.
