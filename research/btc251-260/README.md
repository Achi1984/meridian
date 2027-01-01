# BTC251–260 · Relative Stärke vor dem Einstieg

Vorab #3765 auf #3753. Die 581 Termine liegen über dem BTC-200-Tage-Mittel im positiven BTC20-Regime. Zeit UTC, Januar bis November. 2022 gab es keine geeigneten Termine. ADA, XLM und XRP nur 2026. Keine Änderungen an früheren Ergebnissen.

BTC251–254. Für jeden Signalabschluss genau 101 Viertelstundenschlüsse bis eine Minute vor dem geplanten Einstieg. Die ersten 97 Preise liefern 96 einfache Renditen. Beta entspricht Kovarianz der Altcoin- mit den BTC-Renditen geteilt durch BTC-Varianz. Die letzte Stunde geht nicht in die Schätzung ein. Von der Altcoin-Stundenrendite wird Beta mal BTC-Stundenrendite abgezogen. Nur ein strikt positives Ergebnis zählt als relative Stärke. Die Methode aus BTC190 bleibt unverändert. Kein Vergleich mit zukünftigen Kursen.

BTC255–258. Volumen relativ zum Median der 96 vorherigen Kerzen und Anteil der aggressiven Käufer am Basisvolumen der abgeschlossenen Signalkerze. 53 gemeinsame ALGO/DOT-Termine vor Ausführung. 248 von 289 ALGO-Signalen und 187 von 227 DOT-Signalen bestehen den Stärketest. Die Wirkung nach Kosten steht in #3766.

Die DOT-Minute 30.11.2023 um 12:35 enthält 5.943,7 Gesamtvolumen und 12.524,4 Taker-Käufe. Das über SHA256 verifizierte aggTrades-Tagesarchiv ergibt 28.034,2 Gesamtvolumen und bestätigt die Kaufmenge. Lokale Korrektur nur im Speicher. audit.py prüft die verbleibenden 46 Viertelstunden einschließlich der betroffenen Kerze. Der einzige Signalkandidat bleibt erhalten. Auch die Merkmalsdatei ist bytegleich zur Diagnose vor der Korrektur. Keine Änderung der Archive.

BTC259–260. Copilot #3769 bei 7a893fd7 bestätigt alle 581 Residuen mit Toleranz 1e-10. Zwei lokale Tests, drei Referenztests. Beide CSV-Dateien im zweiten Lauf identisch.

Python 3.11+, pandas, numpy und curl. Erster Lauf lädt öffentliche Archive von Binance USD-M. Ab Branchwurzel ausführen.

```sh
cd research/btc251-260
python strength.py
python audit.py
python -m unittest
```

Optional mit strength_ref.py aus #3769 im Python-Pfad prüfen über `python -c 'from strength import run; from strength_ref import residual; print(run(residual))'`.
