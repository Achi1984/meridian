# Gegenbewegung nach CPI und US-Arbeitsmarkt

[Vorabregeln #2290](https://github.com/Achi1984/meridian/issues/2290) · [Übersicht](summary.csv) · [Abdeckung](coverage.csv) · [Abruf](https://github.com/Achi1984/meridian/actions/runs/51245563667)

Keine der 200 Zeilen besteht die Hürde. Historische Exploration mit bereits aus #2289 bekannten Terminen und teilweise bekannten Kursen. Weder unabhängige Bestätigung noch Paper- oder Vorwärtsergebnis. Keine Freigabe.

## Drei Filter gleichzeitig

USDT netto je Signal bei 1.000 USDT Einsatz, ungefüllte Maker-Orders mit null. Alle Taker-Einstiege im Modell ausgeführt. Strich bedeutet kein Signal. Primär 120 Sekunden. Zeitpunkte und Gruppen überlappen, nie addieren.

| Zeitraum | Markt | Sekunden | Signale | Maker-Fills | Maker | Taker |
|---|---|---:|---:|---:|---:|---:|
| 2024-25 | ETH | 30 | 9 | 9 | +0,39 | -0,61 |
| 2024-25 | ETH | 60 | 12 | 11 | -1,20 | -2,58 |
| 2024-25 | ETH | 120 | 12 | 11 | -6,14 | -7,32 |
| 2024-25 | ETH | 300 | 10 | 10 | -0,70 | -1,62 |
| 2024-25 | ETH | 900 | 11 | 10 | -0,76 | -2,14 |
| 2024-25 | BTC | 30 | 4 | 4 | +1,44 | +0,54 |
| 2024-25 | BTC | 60 | 8 | 3 | -0,89 | -3,16 |
| 2024-25 | BTC | 120 | 7 | 7 | -5,79 | -6,69 |
| 2024-25 | BTC | 300 | 7 | 7 | -1,72 | -2,62 |
| 2024-25 | BTC | 900 | 10 | 7 | +0,63 | -0,70 |
| 2026 | ETH | 30 | 0 | 0 | – | – |
| 2026 | ETH | 60 | 3 | 3 | +1,79 | +0,89 |
| 2026 | ETH | 120 | 2 | 2 | +14,27 | +13,37 |
| 2026 | ETH | 300 | 4 | 1 | -0,61 | -2,01 |
| 2026 | ETH | 900 | 4 | 4 | +1,12 | +0,19 |
| 2026 | BTC | 30 | 0 | 0 | – | – |
| 2026 | BTC | 60 | 4 | 4 | +3,80 | +2,90 |
| 2026 | BTC | 120 | 3 | 3 | -0,80 | -1,70 |
| 2026 | BTC | 300 | 3 | 0 | +0,00 | +1,56 |
| 2026 | BTC | 900 | 1 | 1 | +9,52 | +8,62 |

ETH 2026 bei 120 s kommt von zwei Trades. Am 11.09. +26,31 USDT und am 04.12. +2,24 USDT als Maker. Das Orderbuch allein wählt bereits dieselben zwei aus. Der Volumenfilter allein lässt alle zwölf Basissignale durch. Ohne Filter −0,88 USDT je Maker-Signal. 2024–25 verschlechtert die Kombination das Maker-Ergebnis von −3,39 auf −6,14. Aus dem Vorzeichenwechsel folgt kein stabiler Vorteil.

## Aussagekraft

Der Umsatzfilter lässt alle 374 Basissignale durch. Die Kombination entspricht hier Orderbuch und Rücklauf. 325 Maker-Fills stehen 374 Taker-Fills gegenüber. Bei gleicher Ausführung erklärt bereits die angenommene Differenz der Einstiegskosten von 9 bp rund 0,90 USDT pro Trade. 2026 erreicht keine Gruppe mehr als zwölf Fills, die Kombination in keinem Abschnitt mehr als zwölf. Damit sind die verlangten zehn je Richtung unerreichbar. 186 von 200 Gruppen sind zu klein, darunter alle 2026-Gruppen. Keine Ablehnung aufgrund ausreichender Evidenz für diese Teilgruppen. Die übrigen 14 scheitern am getrimmten Kostenstress. Alle 150 berechenbaren getrimmten Stressmittel sind negativ (bestes −2,49 USDT), 50 bleiben leer. ETH und BTC reagieren oft am selben Tag.

## Methode

- Kalender aus [#2289](https://github.com/Achi1984/meridian/pull/2289), alle 69 enthaltenen CPI/NFP-Veröffentlichungen ab Januar 2024 bis 10.12.2026 um 08:30 New York. Keine Konsensauswahl. Bybit linear, 138 Tagespaare von Buch und Trades. Die Tagesarchive sind nur bis zum benötigten Ausschnitt verarbeitet. Quellen im Feld url und https://public.bybit.com/trading/{coin}/{coin}{day}.csv.gz. prefix ist der SHA-256 des gelesenen komprimierten Buchdatenpräfixes. Alle Auszüge sind im PR eingefroren.
- Mid direkt vor der Meldung bis +30 s mindestens 30 bp absolut. Gegenrichtung, solange derselbe Ausschlag am Entscheidungspunkt noch das ursprüngliche Vorzeichen hat. Letztes Buch bis Entscheidung nach Börsenzeit ts. Top fünf Mengen je Seite, normalisierte Differenz in Handelsrichtung ≥10 %. Umsatz [0,30 s) mindestens dreimal so groß wie ein mittleres 30-s-Intervall der fünf Minuten davor. Rücklauf ≥20 % vom stärksten Ausschlag in Impulsrichtung seit Meldung. Basis, jeder Filter einzeln und alle gemeinsam.
- Erster Buchstand ab Ziel plus 500 ms. Taker über die Gegenseite, Spread und Tiefe in der Ausführung, zusätzlich je Seite 6 bp Gebühr und 5 bp Slippage. Maker zu bestem eigenen Preis mit 2 bp, nur bei aggressivem Durchhandel innerhalb der folgenden fünf Sekunden, Berührung reicht nicht. Keine Nachorder. Beide schließen dieselbe Basismenge bei +1800 s plus 500 ms als Taker. Abweichung zur Zeitangabe in #2290. Die vorab festgelegte Ausstiegsregel bleibt unverändert. Alle Ausstiege liegen 500–609 ms nach 09:00 New York, also nach 13:00 oder 14:00 UTC. Das Modell setzt null Funding unter der Annahme der Abrechnung um 00/08/16 UTC an. Der [historische Abgleich](https://github.com/Achi1984/meridian/actions/runs/51248663452) über funding.py war mit HTTP 403 gesperrt. [Dynamische Intervalle](https://www.bybit.com/en/press/post/bybit-launches-dynamic-settlement-frequency-system-for-perpetual-contracts-bltcd0548e9d1b5c84a) sind möglich. Eine lückenlose tatsächliche Kostenabrechnung ist damit nicht bestätigt. Als nachträgliche Sensitivität würde auch eine pauschale Gutschrift von 1 USDT je Fill das beste getrimmte Stressmittel nur auf −1,49 heben. Dies ist keine Obergrenze für Funding. Modellannahmen, keine gemessenen Latenzen, Warteschlangen, Teilfüllungen, Losrundung oder individuellen Gebühren. Taker und Maker können verschiedene Trades enthalten.
- 374 zeitlich überlappende Signale vor Zusatzfiltern, jeweils zwei Ausführungsmodelle. per_signal enthält Nichtfüllungen mit null. per_fill, double, ex5 und double_ex5 je Ausführung. Stress verdoppelt Gebühren und Zusatzslippage, die fünf besten Fills werden je Kostenstufe separat entfernt. Leere Mittel bei fehlenden Beobachtungen. Mindesthürde je Abschnitt zehn Long- und zehn Short-Ausführungen und positives getrimmtes Stressmittel.
- Reproduktion im Studienordner mit Python 3.12 über python -m unittest discover, sha256sum -c inputs.sha256, python report.py und sha256sum -c outputs.sha256. CI liefert ledger.csv. Für neue Rohdaten in separater Kopie collect.py je einmal mit Partitionsnummer 0 bis 5 starten. Kein laufender Dienst.
