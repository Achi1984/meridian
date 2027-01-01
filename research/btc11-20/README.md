# BTC11–20 · Was bleibt von ALGO 120 nach einem BTC-Ausbruch?

[Vorab festgelegt in #3513](https://github.com/Achi1984/meridian/issues/3513) auf [BTC02–10](../btc02-10/README.md). Januar bis November 2026, UTC. Zeitlich separat von der Studie 2025, frühere Verwendung durch andere Meridian-Studien möglich. Eine erneute Optimierung auf diesen Daten würde die Aussagekraft mindern.

**Entscheidung** · Den Filter im Forschungsstand behalten. Die Ergebnisse sind zu abhängig vom Ausführungszeitpunkt und vom September für eine Übernahme. Keine Änderung am Paperbetrieb.

## BTC16–20 · Hauptvergleich

BTC16 berechnet das [V12.61-Signal](../../scripts/reversal120/paper.py) aus jeweils drei abgeschlossenen 5-Minuten-Kerzen je Viertelstunde. Binance USD-M ALGOUSDT, Volumen in Basiseinheiten. Hoch mindestens 2 % über der Eröffnung vor vier Viertelstunden, letzte Kerze rot, Schluss mindestens 0,5 % unter Hoch und Volumen mindestens 1,5-mal Median der 96 vorherigen Kerzen. Einstieg zur nächsten Eröffnung, Verkauf acht Intervalle später. Frühestens dann ist ein neues Signal möglich. Der Zeitraum erlaubt auch den vollständigen verzögerten Ausstieg.

BTC17 nutzt den letzten strikten Ausbruch der BTC-Tageseröffnung aus der Spanne der vorigen 20 Eröffnungen. Ab Dezember 2025 zählt die letzte Richtung bis zum entgegengesetzten Ausbruch. Ein BTC-Preis genau zum ALGO-Einstieg zählt erst für spätere Einstiege. Bei unbekannter Richtung keine Freigabe. 62 Signale im Aufwärtstrend, 97 im Abwärtstrend und kein unbekannter Fall. Kein Nachrücken. [Einzelrenditen als Dezimalzahlen](algo.csv).

BTC18 · [Kontovergleich](score.csv) jeweils mit Wiederanlage des gesamten verfügbaren Kapitals ohne Hebel, unverzinstem Cash und maximalem Rückgang an abgeschlossenen Trades. Die Spalte pnl1000 summiert zusätzlich die Einzelbeträge bei fix 1.000 USDT Nominal ohne Wiederanlage. Der anteilige Vergleich verteilt 62/159 des Kontos auf jeden Basistrade. Dieser Anteil war erst rückblickend bekannt und dient ausschließlich der Einordnung.

| Ausführung | Kosten je Seite | Alle | Gleicher mittlerer Einsatz | BTC aufwärts | Rückgang gefiltert |
|---|---:|---:|---:|---:|---:|
| Modellzeit | 7 bp | −32,48 % | −13,48 % | +21,48 % | 11,61 % |
| Modellzeit | 14 bp | −45,98 % | −20,68 % | +11,38 % | 16,67 % |
| 30 Minuten später | 7 bp | −28,75 % | −11,62 % | −0,61 % | 14,02 % |
| 30 Minuten später | 14 bp | −43,00 % | −18,97 % | −8,88 % | 18,27 % |

BTC19 verschiebt Ein- und Ausstieg gemeinsam. Die Richtung wird am ursprünglichen Termin eingefroren. Gebühren einschließlich Schlupf auf den jeweiligen Umsatz, historische Fundingraten nach Einstieg bis einschließlich Ausstieg zum jeweiligen ALGO-Open wie im Paper-Modell. Das sind hypothetische Ausführungen an einem anderen Handelsplatz als OKX. [QT146–150](https://github.com/Achi1984/meridian/pull/3517) prüft den tatsächlichen Belegstand.

BTC20 maximiert den empirischen logarithmischen Zuwachs auf [0,1] je Arm. Ab 30 strikt zuvor geschlossenen Geschäften wird ein Viertel dieser Quote mit n/(n+30) multipliziert. Bis dahin und bei nichtpositivem Mittelwert bleibt das Kapital unverzinst. Bei 7 bp stehen gefiltert 32 Entscheidungen zur Verfügung, davon 14 mit Einsatz. +3,10 % gegenüber +0,77 % bei rückblickend gleichem Durchschnittseinsatz. Mit Verzögerung −0,56 % gegenüber +0,02 %. Die ungefilterte Kelly-Rechnung setzte durchgehend aus. Ein besseres Ergebnis gegenüber Vollanlage ist kein Nachweis für besseres Timing.

Zusätzliche Diagnose nach dem ersten Lauf · [Monate mit Signalen](months.csv) und [Konzentration](concentration.csv). September +23,14 %, ohne diesen Monat über alle übrigen Zeiträume −1,35 %. Die Monate Februar, Juni und November enthalten keine freigegebenen Trades. Ohne den besten Einzeltrade verbleiben +10,54 %. Bei 1.000 USDT Start und maximal 1.000 USDT je Einstieg wie im Paperkonto sind es 1.206,40 USDT am Ende, mit Verzögerung 999,26 USDT. Kein Ausschluss eines Monats im Haupttest.

## BTC11–15 · Separater Long-Test

Unveränderte BTC02-Termine mit vier Tagen Abstand auch nach Short. 18 Long-Ausbrüche. [Alle Varianten](long.csv) und [Körbe](long_trades.csv). Gleichgewichtete ETH, DOGE, SOL, STX, 1000PEPE und ALGO. Nach 5, 15 bzw. 60 Minuten plus weiteren fünf Minuten bis zum Einstieg für 72 Stunden halten. Insgesamt 1 % des Kontos isolierte Margin je Korb. 3×, 5× und 10× bei 11 bzw. 22 bp je Seite, historische Fundingraten auf Markpreis, modellierte Barriere bei 0,5 % Mindestmargin einschließlich Ausstiegskosten. Alle neun Basisergebnisse liegen zwischen +0,39 und +1,11 %, unter Kostenstress +0,27 bis +0,72 %. Nach Weglassen des jeweils besten Korbs sind alle Ergebnisse negativ. Die gleichen Termine wiederholen sich über alle Vergleiche. Keine Kelly-Auswertung unter 30 Abschlüssen.

## Daten und Reproduktion

[Binance Public Data](https://github.com/binance/binance-public-data) · [212 Monatsarchive](pins.txt) mit Kursen, Markpreisen und Funding. In allen sechs Markpreisreihen fehlt der 29. Juni im Monatsarchiv. [Sechs Tagesarchive](gap_pins.txt) ergänzen die 288 Kerzen je Markt. Keine Interpolation. SHA256-Abgleich gegen Anbieter und gespeicherte Liste, vollständige Zeitraster und Prüfung der Fundingabstände. Die Testreihe endet am 30. November.

Aus research/btc11-20 mit Python 3.11+, pandas, NumPy und curl `sh run.sh`. Daten in data/ bleiben lokal. Sieben Tests. Für `python check_refs.py` zusätzlich zum PYTHONPATH aus run.sh die Module aus [Copilot #3516](https://github.com/Achi1984/meridian/pull/3516) bei d259f5b1cd59bf3a0114a05883b0fa5ce0cebf25 und [Claude #3515](https://github.com/Achi1984/meridian/actions/runs/53146530869) bereitstellen. Alle 365 Tageszustände einschließlich Dezember-Vorlauf, 159 Einstiege und 636 Nettorechnungen stimmen überein. 15 Referenztests bestanden.
