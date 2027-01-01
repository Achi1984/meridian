# TTF31–60 | Schutz vor Trendwechseln

[Vorabplan #3813](https://github.com/Achi1984/meridian/issues/3813) auf #3812. 2022–2026 sind bekannte Entwicklungsdaten. Keine Auswahl nach dem besten Rückblick. Die primäre Kombination verfehlt das Drawdownziel von 20 %. Keine Betriebsfreigabe.

| Test | Ende in USDT | Maximaler Rückgang | 14 bp | 14 bp und ein Tag später |
|---|---:|---:|---:|---:|
| TTF30 | 2854,27 | −43,37 % | 2751,75 | 2885,54 |
| 31–35 BTC unter SMA20 gekreuzt | 3016,35 | −40,88 % | 2786,28 | 2972,80 |
| 36–40 Divergenz | 3193,07 | −37,71 % | 3046,57 | 2926,64 |
| 41–45 ATR | 2594,19 | −42,80 % | 2494,25 | 2669,66 |
| 46–50 Erholung auslassen | 3186,01 | −44,25 % | 3088,85 | 2878,63 |
| 51–55 Separates Shortkonto | 1021,49 | −26,36 % | 967,86 | 995,60 |
| 56–60 Kombination Long | 3071,80 | −41,31 % | 2847,47 | 2777,62 |
| Halbe Basisposition | 1828,50 | −24,20 % | 1795,12 | 1832,93 |

## Regeln

Je 1000 USDT, 7 oder 14 Basispunkte je Seite inklusive modellierter Reibung. Tagesende UTC, Ausführung zum folgenden Open, im Stress einen Tag später. Montagsziel aus TTF30 hat Vorrang vor Schutzsignalen. Der Wochenbeginn setzt Einstiegsreferenz, ATR-Stopp und Reduktion auch bei weiter gehaltenen Coins zurück. Nur Änderungen kosten Gebühren. Kein Wiederaufbau bis zur nächsten Wochenentscheidung. Keine Intraday-Stops. Die verzögerte Variante verschiebt den gesamten Wochenzyklus auf Dienstag. Marktindikatoren dürfen den letzten vor Einstieg beobachteten Schluss nutzen, der ATR-Stopp beobachtet nur Schlüsse seit Kauf.

1. BTC von mindestens SMA20 auf darunter schließt alle Longs.
2. BTC im Siebentagesplus bei weniger der fünf Altcoins über SMA50 als sieben Tage zuvor halbiert alle Longs einmal pro Woche. Die historische Top-100-Reihe bleibt diagnostisch.
3. Pro Coin ab dem ersten positiven Schluss relativ zum Wochenkauf gilt der höchste bisherige Schluss abzüglich dreier einfacher ATR14. Der Stopp darf nur steigen. Schluss am oder unter dem Stopp löst Verkauf aus.
4. Erholungswochen bleiben in Cash. Nur 9 von 25 wechselten in den nächsten vier Wochen mindestens einmal in die breite Aufwärtsphase. Überlappungen sind möglich.
5. Separates BTCUSDT USD-M Shortkonto, 50 % Nominal nur in Cash-Wochen bei BTC unter SMA50 unter SMA200. Wöchentliche Glattstellung vor Neubeginn. 77 Positionen, 63,02 USDT Kosten und +30,44 USDT Funding im Basistest. Binance-Raten mit 8h-Markpreis-Open als Näherung am Abrechnungstermin. Mitternachtszahlung an ausgehende Position. 5478 Termine. Vier fehlende Markpreis-Tage der Monatsarchive und Dezember 2026 aus Tagesarchiven. Keine Simulation von Liquidationen oder tatsächlichen Fills.
6. Kombination mit Priorität Kreuzung, ATR, Halbierung und ohne Erholung. Vergleich mit pauschal halben Zielgewichten.

## Interpretation

Der Vorteil der Divergenz gegenüber der Basis schrumpft im Verzögerungstest auf 41,10 USDT. Im Jahr 2024 lag sie deutlich vorne, 2023 und 2025 hinten. Die Kombination bleibt im Verzögerungstest unter der Basis. Die ATR-Regel löste allein nur acht Einzelverkäufe aus. Datenmenge und Mehrfachvergleiche erlauben keinen gesicherten Vorteil.

results.json enthält alle 24 Rechnungen inklusive Jahreswerten. impact vergleicht Wochenrenditen vor der jeweiligen Umschichtung bis vor die nächste, inklusive letzter Teilwoche und Schlussverkauf. positive und negative delta sind Summen in Prozentpunkten. avoided_loss und foregone_gain begrenzen die Differenz auf den ursprünglichen Verlust bzw. Gewinn. Kein Zinseszins in diesen Summen. Gebühren können auch Folgewochen verändern. daily.csv enthält die sieben Long-Kurven zu 7 bp. Drawdown ab Start und anschließend nach Tagesschluss.

## Wiederholung

Im Ordner research/ttf60 mit Python 3.11+ und curl. Acht synthetische Tests über `python -m unittest`. Spotdateien gemäß ../ttf30/README.md in data/ bereitstellen. Zusätzlich je SYMBOL.hl aus denselben Cubrik-Tageskerzen als Datum,High,Low in derselben Reihenfolge und Formatierung. Externe Rohdaten sind nicht im Repository. `python futures.py` lädt öffentliche Binance-Vision-Archive. `python run.py` prüft die Spot-Hashes und drei Basisrechnungen, erzeugt Bericht und Tageskurven. Hashes aller Eingaben im Bericht vergleichen.

Copilot #3816 bestätigte über die unabhängige Funktion max_drawdown alle 21 Long-Rückgänge auf drei Nachkommastellen. Separate Nachrechnung mit Bisektion bestätigte Basis und Kombination. Claude-Auftrag #3815 für ATR separat offen.
