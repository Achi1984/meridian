# M20.106–110 · Vorwerte bei Rotationseinstiegen

Alle drei Merkmale waren für 430 verschiedene Einstiege verfügbar. Die Abrechnung mit 7 und 14 Basispunkten je Seite ändert die Gewinnklasse einzelner Trades. Sie erzeugt keine weiteren unabhängigen Beobachtungen. [Die Tabelle](factors.csv) trennt die Rotation insgesamt (both), ihren ALGO-Anteil (algo) und die übrigen Longs (long).

## Verfahren

- **106 · Funding.** Wie in #2944 wird der letzte dokumentierte Abrechnungssatz in Basispunkten verwendet, der mindestens eine Minute und maximal acht Stunden plus eine Minute zurückliegt. Intervalllängen und Handelsplätze können abweichen. Der Satz ist keine Hochrechnung der Kosten.
- **107 · Volatilität.** Standardabweichung der letzten 20 einfachen Tagesrenditen des gehandelten Coins, mit Stichprobenkorrektur und dem Faktor √365, in Prozent. Quelle sind die letzten vollständigen Viertelstundenkerzen der UTC-Tage D−21 bis D−1 aus prüfsummenvalidierten Binance-Spotarchiven. Das sind externe Vergleichskurse auch für OKX.
- **108 · Trend.** Die gerichtete Effizienz ist die Differenz zwischen letztem und erstem Schlusskurs des gleichen Fensters geteilt durch die Summe der absoluten täglichen Kursänderungen. Die Skala reicht von −1 bis +1. Bei konstanten Kursen bleibt sie leer. Daten des Einstiegstags D gehen weder in Trend noch in Volatilität ein.
- **109 · Vergleich.** Die Zeilen für early decken den 29.01.2022 bis 31.12.2023 ab, OKX den 29.01.2024 bis 30.11.2026. Jahreswerte beziehen sich auf das Einstiegsjahr innerhalb dieser Fenster. Der Datensatz stammt aus der ursprünglichen Rotation mit 500 USDT. Das unabhängige ALGO-Konto zählt nicht mit.

## 110 · Einordnung

| Einstiegsjahr | Einstiege | Funding in bp | Volatilität | Trend |
|---|---:|---:|---:|---:|
| 2024 ab 29.01. | 114 | 0,768 | 77,80 % | +0,147 |
| 2025 | 74 | 0,305 | 76,76 % | −0,157 |
| 2026 bis 30.11. | 61 | 0,183 | 58,60 % | −0,210 |

Mediane der gesamten Rotation. Die geringere Volatilität 2026 ist mit kleineren Kursbewegungen vereinbar. Die Zusammensetzung der Trades änderte sich ebenfalls. Bei den übrigen Longs sinkt die Medianvolatilität von 75,11 % über 70,78 % auf 46,20 %. Diese Beobachtung belegt keinen kausalen Zusammenhang.

Die Spalte prob_win_higher gibt an, in welchem Anteil aller Gewinner-Verlierer-Paare das Merkmal beim Gewinner höher lag. Gleichstände zählen halb. Bei 14 bp liegen diese Anteile für die übrigen Longs im frühen und späten Fenster bei 49,9 und 47,3 % für Funding, 50,7 und 50,6 % für Volatilität sowie 53,7 und 53,0 % für Trend. Bei ALGO verschiebt sich der Volatilitätsvergleich von 46,5 auf 70,1 %. Das liefert keine stabile Trennung über beide Fenster. Die Paare sind abhängig. Aus den deskriptiven Vergleichen werden keine Schwellen abgeleitet. Historische Empfangslatenzen und Revisionen sind unbekannt.

## Reproduktion

Im Modulordner mit Python 3.11. DATA bezeichnet den bestehenden Archivordner aus #2939 und #2944, OLD die früheren M19-Module und ENTRIES die von trades81.py erzeugte entries.csv aus #2944. Die Eingabedatei wird per SHA-256 abgeglichen.

```sh
export PYTHONPATH=../m20:../m20next:../m2061:../m2081:$OLD
python factors.py "$DATA" "$ENTRIES" | diff -u factors.csv -
python -m unittest test_factors
```
