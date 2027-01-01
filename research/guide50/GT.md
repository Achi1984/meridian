# GT01–20 · Trendtrades nach Bitcoin-Marktphase

Die 1.990 Trades aus [Guide20](../guide20/ledger.txt) bleiben unverändert. Die Gruppen zeigen historische Beiträge und keine neuen Kontosimulationen. Die Summen mehrerer Zeilen überschneiden sich.

| ID | Auswahl | Trades | UTC-Tage | Verluste | Frühstopps | R | R/Trade | 2× Kosten R | Ohne besten Tag R | 2025 R |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GT01 | Alle | 1990 | 610 | 1376 | 446 | 219,89 | 0,110 | 145,78 | 115,62 | -72,84 |
| GT02 | BTC aufwärts | 730 | 260 | 495 | 174 | 233,78 | 0,320 | 203,96 | 129,52 | -31,27 |
| GT03 | BTC abwärts | 797 | 225 | 566 | 203 | -77,30 | -0,097 | -104,71 | -112,22 | -80,01 |
| GT04 | BTC seitwärts | 463 | 192 | 315 | 69 | 63,41 | 0,137 | 46,53 | 6,38 | 38,45 |
| GT05 | BTC aufwärts · Long | 663 | 233 | 461 | 159 | 190,50 | 0,287 | 163,05 | 86,24 | -26,42 |
| GT06 | BTC aufwärts · Short | 67 | 34 | 34 | 15 | 43,28 | 0,646 | 40,91 | 25,43 | -4,85 |
| GT07 | BTC abwärts · Long | 81 | 62 | 65 | 28 | -24,39 | -0,301 | -27,14 | -31,18 | -17,57 |
| GT08 | BTC abwärts · Short | 716 | 177 | 501 | 175 | -52,92 | -0,074 | -77,57 | -87,83 | -62,45 |
| GT09 | BTC seitwärts · Long | 199 | 113 | 156 | 46 | 45,15 | 0,227 | 37,10 | -11,87 | 38,83 |
| GT10 | BTC seitwärts · Short | 264 | 94 | 159 | 23 | 18,26 | 0,069 | 9,43 | -3,78 | -0,39 |
| GT11 | Mit BTC | 1379 | 409 | 962 | 334 | 137,58 | 0,100 | 85,48 | 33,32 | -88,87 |
| GT12 | Gegen BTC | 148 | 96 | 99 | 43 | 18,89 | 0,128 | 13,77 | 1,05 | -22,42 |
| GT13 | 2024 | 648 | 218 | 433 | 131 | 217,39 | 0,335 | 194,11 | 113,13 | — |
| GT14 | 2025 | 727 | 196 | 509 | 165 | -72,84 | -0,100 | -98,66 | -129,86 | -72,84 |
| GT15 | Jän–Nov 2026 | 615 | 196 | 434 | 150 | 75,33 | 0,122 | 50,34 | 26,84 | — |
| GT16 | Stopp bis 24 h | 446 | 237 | 446 | 446 | -446,82 | -1,002 | -463,90 | -445,83 | -165,19 |
| GT17 | Stopp später | 1534 | 508 | 925 | 0 | 663,72 | 0,433 | 606,97 | 558,45 | 92,88 |
| GT18 | Mit BTC ohne Top 10 | 1369 | 408 | 962 | 334 | -118,27 | -0,086 | -169,75 | -153,18 | -88,87 |
| GT19 | Mit BTC ohne 2024 | 936 | 253 | 655 | 235 | -34,97 | -0,037 | -70,73 | -69,88 | -88,87 |
| GT20 | Mit BTC ohne XRPUSDT | 1311 | 395 | 906 | 312 | 63,36 | 0,048 | 14,36 | 26,53 | -73,87 |

## Einordnung

- Stopp bis 24 h · 446 von 446 Abschlüssen waren negativ (100,0 %). Diese Verluste summierten sich auf -446,82 R vor Verrechnung mit Gewinnen.
- Stopp später · 925 von 1534 Abschlüssen waren negativ (60,3 %). Diese Verluste summierten sich auf -718,30 R vor Verrechnung mit Gewinnen.
- 10 Endbewertungen ohne Stopp sind in GT16/17 ausgeschlossen.
- GT16 ist ein Näherungswert für Fehlausbrüche. Er verwendet den ersten Stopp innerhalb von sechs 4h-Kerzen, inklusive nachgezogener Stopps. Eine tatsächliche Rückkehr unter oder über das ursprüngliche Ausbruchsniveau lässt sich damit nicht belegen. Der Austrittszeitpunkt ist erst nach dem Einstieg bekannt.

## Methode

BTCUSDT-Stundenschluss unmittelbar vor dem Einstieg gegen denselben Schluss 168 Stunden zuvor. Über +2 % gilt als aufwärts, unter −2 % als abwärts, dazwischen einschließlich der Grenzen als seitwärts. Mit BTC bedeutet Long bei Anstieg oder Short bei Rückgang. Seitwärts gehört zu keiner Richtungsgruppe. Die Einteilung setzt zum Kerzenwechsel verfügbare Kurse voraus.

R bezieht sich auf den ursprünglichen Stoppabstand plus 16 Basispunkte des Einstiegskurses. Die Abrechnung umfasst gebuchtes Funding und 8 bzw. 16 Basispunkte je Seite. Verluste zählen negative Nettoergebnisse bei einfachen Kosten. Der beste UTC-Tag fasst alle Einstiege desselben Tages der jeweiligen Zeile zusammen. GT18 und GT20 entfernen rückblickend die stärksten Einzeltrades bzw. den stärksten Markt nach Basis-R. Diese Diagnosen sind keine handelbaren Filter.

Reproduktion mit `python3 gt50.py btc.csv`. BTC-Datei SHA-256 `2e7aee3e8badaca54e974573cc600df3f9c745654f2b29e9cc180486d9c05410`.
