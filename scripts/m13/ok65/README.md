# Meridian M13.61–65 · Abrechnung und Konzentration

24.12.2026 · [Vorabplan #2381](https://github.com/Achi1984/meridian/issues/2381) · [Claude-Referenz #2382](https://github.com/Achi1984/meridian/issues/2382) · Basis [#2380](https://github.com/Achi1984/meridian/pull/2380)

**Keine Übernahme.** Das Wochenlimit reduziert auf beiden Börsen den Anteil der fünf besten Wochen. Auf Binance sinkt dabei auch das Ergebnis nach Entfernung dieser Wochen deutlich. Für OKX fehlen exakte Markpreise und Ausführungsnachweise. Historische Forschung vom 01.12.2021 bis 30.11.2026 UTC auf bekannten Daten. 2027 ist reserviert. Keine Änderung an Diensten, Paperkonten oder Vorwärtstests.

## M13.61 · Zahlungsabgleich

Auf den 45 unveränderten Ausführungen der OKX-Funding-Variante aus #2380 ergeben sich 955 Zahlungen. Bei ZORA und KGEN endete der Trade vor der ersten Buchung. Jede Zahlung nutzt die bis zu diesem Zeitpunkt offene Menge. Das Intervall ist (Einstieg, Ausstieg], die Halbierung zählt für spätere Zahlungen. Claudes separate Funktion bestätigt alle 45 Summen. Sie prüft die Rechnung mit denselben Eingaben.

Bei WLD, JTO und STX trat die erste Zahlung 11, 9 bzw. 16 Sekunden nach Einstieg auf. In #2380 verwies der Index −1 bei dieser Zahlung auf das Ende des Pfads. Der neue Lauf lädt die Stunde vor Einstieg nach und verwendet den vorherigen Schlusskurs. Funding bei festen Ausführungen ändert sich von −3,172865 auf −3,178735 USDT. Das Ergebnis beträgt +122,782264 USDT. Mit neu berechneten Folgegrößen sind es +122,781510 USDT. Die Kontrollen in results.csv ersetzen für diese Untersuchung die OKX-Vergleichswerte aus #2380.

Die [OKX-Raten](https://www.okx.com/historical-data) sind archiviert. Der tatsächliche [Abrechnungsmarkpreis](https://www.okx.com/help/perps-funding-fee-mechanism) ist weiter offen. Verschiebt man jeden Ersatzpreis um 1 % jeweils gegen oder zugunsten des Shorts, liegt das Ergebnis bei unveränderten Ausführungen zwischen +122,68 und +122,89 USDT. Das ist ein Szenario ohne erneute Signalauslösung, kein Konfidenzintervall. Einzelbeträge in payments0–2.csv und Summen in cash.csv.

## M13.62 · Wochenlimit

Je 1.000 USDT, dieselbe Risikoregel und 10 Basispunkte je Seite. Das Wochenlimit lässt aus dem jeweiligen historischen Kandidatenbestand nur das erste Signal pro ISO-Woche zu, bei Gleichstand alphabetisch und ohne Ersatz. Die fünf besten positiven Einstiegswochen werden zur Diagnose vom Ergebnis abgezogen, ohne spätere Größen neu zu berechnen. Konzentration ist ihr Anteil an der Summe aller positiven Wochen. Stress verdoppelt die Kosten auf 20 Basispunkte je Seite und entfernt die fünf besten Wochen dieses Laufs.

| Markt und Variante | Trades | Ergebnis USDT | Max. Rückgang | Konzentration | Stress USDT |
|---|---:|---:|---:|---:|---:|
| OKX Funding | 45 | +122,78 | 2,97 % | 57,11 % | −2,90 |
| OKX Funding mit Wochenlimit | 38 | +114,24 | 2,95 % | 53,39 % | +7,19 |
| Binance Funding | 138 | +283,19 | 4,90 % | 37,38 % | +81,32 |
| Binance Funding mit Wochenlimit | 75 | +104,59 | 2,84 % | 24,69 % | +24,17 |

Die geringere Konzentration auf OKX kostet 8,54 USDT. Auf Binance kostet sie 178,60 USDT. Die unterschiedlichen Stichproben erlauben keinen direkten Nachweis eines Börsenvorteils. Die OKX-Auswahl behält die 61 vollständigen Ersatzpreis-Pfade aus #2380 bei. Die rückblickende Auswahl vollständiger Historien kann verzerren.

## M13.63 · Liquidität

45 Einstiege, acht Teilkäufe und 45 Ausstiege. Volumen und aktive Minuten der 45 Vorstunden vor Einstieg stimmen mit den gesonderten Trade-Archiven überein. Für STX und WLD fehlen vier USDT-Umsätze. Bei 16 von 94 auswertbaren Vorgängen überstieg die Modellorder 1 % des Umsatzes der abgeschlossenen Vorminute. Beim ENA-Ausstieg entsprach sie 94,46 %. Der höchste Vorstundenanteil lag bei 0,157 % (VVV). Umsatz misst Aktivität. Verfügbare Tiefe am Ausführungspreis bleibt offen. Details in liquidity.csv.

## M13.64 und M13.65 · Schutzregeln und Freigabe

Squeeze gemäß #2374 ab 5 % Kursanstieg in 60 Minuten mit mindestens verdoppeltem USDT-Umsatz der letzten 15 Minuten gegenüber den 15 Minuten davor. Bei STX und WLD fehlt die gesamte Umsatzreihe. Für diese beiden bleibt der Squeeze-Alarm deaktiviert, die Funding-Regel bleibt verfügbar. Funding ab −0,5 % des Anfangsnominals. Frühestes Signal gewinnt, höchstens eine Halbierung vor dem Stopp. Auf OKX erzielt der reine Squeeze-Schutz +85,68 USDT, kombiniert +95,87 USDT bei 2,82 % maximalem Rückgang und +8,66 USDT im Stress. Die historische Binance-Kombination aus #2374 enthält zusätzlich das Tiefenlimit. Sie ist nur eine Referenz. Alle acht Binance-Kontrollläufe reproduzieren Anzahl, Ergebnis, maximalen Rückgang und Ergebnis ohne fünf beste Wochen.

100 bisherige Tests plus vier neue. Vierwochen-Blockbootstrap mit 20.000 Ziehungen auf Wochenwerten. Alle vier neuen Varianten haben weniger als 100 Trades, t unter 3 und adjustierte p-Werte von 1,00 nach Holm und Bonferroni. Keine erfüllt #2372. Die alten Tests bleiben für die Korrektur mit ihren historischen p-Werten registriert. Keine erneute Optimierung. Vor einer weiteren Bewertung wären zeitgenaue Markpreise und historische Orderbuchdaten für dieselben Kontrakte nötig.

## Wiederholung

Im Ordner scripts/m13/ok65 mit Python 3.11+, NumPy und pandas. Benötigt die bisherigen Binance-Rohdaten einschließlich seven/raw0.gz bis raw7.gz wie in #2366. Für OKX die vier q-Dateien aus dem [isolierten Abruf](https://github.com/Achi1984/meridian/actions/runs/51548921791) verwenden oder die erste Zeile ausführen. source65 prüft die Archivprüfsummen gegen #2380.

```sh
for i in 0 1 2 3; do python quote65.py "$i"; done
python source65.py
python cash.py
python liquidity.py
python study65.py
python -m unittest discover
python -m unittest discover -s independent65
git diff --exit-code -- '*.csv'
```
