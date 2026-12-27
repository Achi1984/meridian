# M20.94–95 · Funding, Open Interest und Nasdaq

Je Kostenstufe umfasst die Auswertung alle 430 Einstiege des Rotationsteils aus #2939 nach Zusammenfassung der Teilverkäufe. Der eigenständige ALGO-Bot bleibt außen vor. Die Spalte bp enthält Kosten je Seite. Die Merkmale sind historische Diagnosewerte. Sie verändern weder Handelsfreigabe noch Positionsgröße.

| Vorwert | Frühe Gewinne | Frühe Verluste | Späte Gewinne | Späte Verluste |
|---|---:|---:|---:|---:|
| Funding in Basispunkten, übrige Longs | 0,280 | 0,384 | 0,286 | 0,440 |
| QQQ-Vortagsrendite in %, übrige Longs | 0,104 | −0,047 | −0,053 | 0,026 |
| OI-Änderung in %, nur ALGO in der Rotation | 0,335 | 1,910 | −0,154 | 0,349 |

Mediane der verfügbaren Beobachtungen bei 14 bp. Die QQQ-Richtung wechselt zwischen Zeiträumen. Das Funding vor profitablen Longs war im Median etwas niedriger, doch Instrumente, Kalender und Handelsplatz unterscheiden sich. Die Vergleiche belegen keinen Vorhersagevorteil.

- Funding ist für 430 von 430 Einstiegen vorhanden. Die letzte modellierte Abrechnung gemäß risk51 liegt mindestens eine Minute und höchstens acht Stunden plus eine Minute zurück. Die Anzeige entspricht dem Satz für das jeweilige Abrechnungsintervall. Die Intervalle können unterschiedlich lang sein.
- Binance USD-M Open Interest in Kontrakten aus SHA-geprüften M19-Archiven, prozentuale Änderung von 65 bis 5 Minuten vor Einstieg. Sämtliche 108 ALGO-Einstiege haben beide Werte. Für die übrigen Longs sind es nur 0 von 147 früh und 8 von 175 spät. Diese selektive Stichprobe erlaubt keine allgemeine Bewertung. Binance OI bleibt auch für OKX-Trades ein externer Indikator.
- QQQ ist ein Nasdaq-100-Proxy. Unbereinigter Schlusskurs am UTC-Vortag gegen den vorherigen Börsenschluss aus dem fixierten Parquet-Stand #2898. Keine Fortschreibung an Wochenenden oder Börsenfeiertagen. Abdeckung 311 von 430, davon 236 der 322 übrigen Longs. Kein intraday Nasdaq-Signal.
- Historische Zeitstempel bilden Abrechnung, Messung und Schlusskurs ab. Die echte Verzögerung bis zum Empfang und spätere Korrekturen sind nicht rekonstruierbar. Fehlende Werte bleiben leer. Keine Nutzung der Werte im Filter.

## Wiederholung

Im Modulordner mit Python 3.11 und PyArrow. OLD bezeichnet die bisherigen M19-Module, DATA den lokalen Archivordner mit den Daten von risk51 sowie m194ctx, m199transfer, m198peer und m19170. PRICES ist prices.parquet aus dem RE134-Cache. FIXED ist das unveränderte fixed.csv von #2939, dessen SHA vorab geprüft wird.

```sh
PYTHONPATH=../m20next:$OLD python context94.py "$DATA" "$FIXED" "$PRICES" | diff -u context94.csv -
python -m unittest test_context94
```
