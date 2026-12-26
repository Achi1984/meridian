# M19.151–155 · Kombinierte Ausstiege und fünf Vergleichsmärkte

**Entscheidung vom 26.12.2026** M19.153 bleibt ALGO-Forschungskandidat. Die Kombination verbessert das Ergebnis in beiden Teilzeiträumen, bleibt dort aber ohne die besten fünf Wochen im Minus. Keiner der fünf Vergleichsmärkte besteht den vollständigen Test. Keine Änderung der Paperbots.

[Vorabplan](https://github.com/Achi1984/meridian/issues/2722) · [Rangliste je Konto](ranking155.csv) · [360 Läufe](scores155.csv) · [Prüfkriterien](gates155.csv) · [349 Signale vor Platzvergabe](signals155.csv)

## M19.153 · Was trägt jede Regel bei?

ALGO Adaptive, 29.01.2024 bis einschließlich 20.12.2026. Startkapital 1.000 USDT, 14 Basispunkte je Seite plus Funding. Angaben in USDT. Die Wochen werden nach dem UTC-Verkaufszeitpunkt gruppiert.

| Regel | Frühe Gesamtverkäufe | Teilverkäufe | Netto | Ohne fünf beste Wochen | Realisierter Drawdown |
|---|---:|---:|---:|---:|---:|
| Adaptive | 0 | 0 | 716,19 | 60,02 | 8,49 % |
| M19.151 Bär | 4 | 0 | 758,27 | 86,33 | 8,49 % |
| M19.152 Bulle | 0 | 6 | 725,59 | 92,12 | 8,49 % |
| M19.153 kombiniert | 4 | 6 | 767,67 | 118,44 | 8,49 % |

Die Kombination ändert zehn von 78 Positionen. Es rückt keine zusätzliche Position nach. Der Anteil der fünf besten Wochen am Nettogewinn sinkt von 91,6 % auf 84,6 %. Bei neuer Kontoführung ab Beginn jedes Teilzeitraums entstehen folgende Ergebnisse.

| Zeitraum | Kontrolle | Kombination | Kombination ohne beste fünf Wochen |
|---|---:|---:|---:|
| 2024–25 | 624,03 | 640,16 | −9,08 |
| 2026 | 92,05 | 127,40 | −29,70 |

Jeder Teilzeitraum verliert bei der Berechnung seine eigenen fünf besten Wochen. Die Restsummen sind daher nicht addierbar. Der Bärenmarktfilter entstand aus vier bereits bekannten Beobachtungen. Die Wiederholung auf ALGO liefert keine unabhängige Bestätigung.

## M19.154 · Übertragung ohne neue Schwellenwerte

Pro Markt ein separates Adaptive-Konto. Die Übertragung verwendet die Signale aus M19.128 vor Platzvergabe, jeweils eigenes Open Interest, Volumen, Preis und aggressive Kaufmenge. Ein- und Ausstiegsbedingungen bleiben gleich. Die 15-Minuten-Daten erfordern eine andere Ausführung als beim ursprünglichen ALGO-Lauf. Jede Variante und ihre Kontrolle verkaufen zur Eröffnung 15 Minuten nach dem jeweiligen Entscheid. Bruchteilige Mengen, keine börsenspezifische Mindestgröße. 14 Basispunkte pro Seite plus Funding.

| Markt | Trades | Früh / halb | Kontrolle | Kombination | Differenz | Ohne beste fünf Wochen |
|---|---:|---:|---:|---:|---:|---:|
| SOL | 32 | 4 / 0 | 228,84 | 125,57 | −103,27 | −202,39 |
| XRP | 51 | 3 / 5 | −282,69 | −241,58 | +41,10 | −402,19 |
| ADA | 82 | 1 / 5 | −340,23 | −328,33 | +11,90 | −496,81 |
| DOGE | 71 | 4 / 7 | 105,95 | 3,97 | −101,98 | −350,97 |
| ETH | 19 | 1 / 0 | 36,88 | 43,60 | +6,71 | −62,54 |

ETH verbessert sich durch genau einen Verkauf. Bei ETH und SOL gab es keinen Teilverkauf. Zwei der drei Verbesserungen betreffen weiterhin defizitäre Konten. Alle fünf Restsummen sind negativ. Die Märkte teilen sich die BTC/ETH-Phase und denselben Kalender. Die fünf Ergebnisse sind keine unabhängigen Wiederholungen.

Von 798 OI-Fenstern waren 795 vollständig. Alle drei Lücken betreffen DOGE am 16.02.2024 um 13 Uhr UTC in einer Bullenphase. Kein OI-Wert wurde geschätzt. Die OI-Regel war dort inaktiv. Prüfsummen der Ausgangsdaten entsprechen M19.128.

### Zusätzlicher Verzögerungstest

[20 ALGO-Läufe mit 15 Minuten Verzug](delay155.csv). Bei unveränderten ALGO-Mengenregeln und doppelt angesetzten Kosten erzielt Adaptive +644,10, die Kombination +693,08 USDT. Der Vorteil bleibt mit +48,98 erhalten. Ohne die fünf besten Wochen fallen die Ergebnisse auf −10,83 bzw. +43,01 USDT. Der realisierte Drawdown beträgt jeweils 10,11 %. Das ist eine nachträgliche Sensitivitätsprüfung. Tatsächliche Paper-Ausführungen sind noch nicht belegt.

## Handelsregeln und Grenzen

- M19.127 bestimmt die Phase beim Einstieg aus den letzten 28 abgeschlossenen UTC-Tagen von BTC und ETH. Seitwärts bleibt Adaptive unverändert.
- M19.151 prüft in Bärenphasen nur den ersten M19.138-Treffer nach 60, 120 oder 180 Minuten ab Signal. Der letzte Schlusskurs liegt über dem Einstieg, das OI von k−35 auf k−5 Minuten fällt und das 30-Minuten-Volumen sinkt gegenüber der vorherigen halben Stunde. Bei positiver 30-Minuten-Rendite und mehr als 50 % aggressiven Käufen hält Adaptive, sonst folgt der vollständige Verkauf.
- M19.152 verkauft in Bullenphasen nach 120 Minuten die Hälfte, falls der Markt über dem Einstieg steht und BTC sowie ETH über dem jeweiligen Signalschluss liegen. Der Rest folgt Adaptive. ALGO rundet den Teilverkauf auf zehn Stück ab.
- Die Kombination führt ausschließlich die für die Einstiegsphase vorgesehene Regel aus. Einstieg fünf Minuten nach Signal. Reguläre ALGO-Ausführung wie M19.140. Verkauf vor Neukauf. Der Drawdown erfasst realisierte Verkäufe, offene Verluste können höher liegen.

## M19.155 · Bewertung und Reproduktion

Vier ALGO-Konten wie M19.145 sowie fünf Transferkonten, jeweils Kontrolle und drei Regeln. Rang nach Netto je Konto im Gesamtzeitraum bei doppelten Kosten. Bei Gleichstand gibt die Reihenfolge der Regeln die Zeilenfolge vor. In den Tabellen ist 0 die Kontrolle. Das Feld passed bewertet einen einzelnen Lauf, accepted erfordert alle sechs Prüfungen. Bei 7 und 14 Basispunkten müssen Gesamtzeitraum, 2024–25 und 2026 jeweils positives Netto von mindestens 90 % der Kontrolle, keinen höheren Drawdown und positiven Rest ohne eigene sowie ohne beste fünf Kontrollwochen erreichen. Der eigene Rest muss die Kontrolle übertreffen. Einzeljahre ergänzend. ALGO Adaptive mit M19.153 besteht drei von sechs Prüfungen. Keine der 27 Varianten besteht alle sechs.

Aus scripts/m19100 mit den eingefrorenen Archiven unter /tmp ausführen. Für die optionale Gegenprobe ref155.py aus [Claude-Auftrag #2723](https://github.com/Achi1984/meridian/issues/2723) auf PYTHONPATH legen. 1.191 übereinstimmende Entscheidungen aus 349 historischen Signalen und 48 synthetischen Fällen für je drei Regeln. Der Vergleich prüft die Auswahl der Verkäufe auf denselben Eingabedaten. Die Jahressperre 2027 bleibt aktiv.

```sh
python study155.py /tmp
python delay155.py /tmp
python -m unittest test_*13[05].py test_*14[05].py test_*15[05].py
python cross155.py
```
