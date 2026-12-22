# Halbierte Kryptoquote bei Aktienmarktschwäche

[Festlegung](https://github.com/Achi1984/meridian/issues/2276#issuecomment-7964649290) · [Korrektur vor der Filterrechnung](https://github.com/Achi1984/meridian/issues/2276#issuecomment-7964672269) · [Alle Fälle](filter.csv)

Der Filter verbesserte 2019–2021 bei beiden Regeln und beiden Titeln in allen drei Kostenszenarien die Nettorendite und verringerte den maximalen Rückgang. 2022–2025 sank die Nettorendite in allen zwölf Vergleichen. Keine Regel erfüllt die Hürde über beide Fenster. Der Filter halbierte die Zielquote an 70 von 1.096 beziehungsweise 373 von 1.461 Tagen.

## Taker-Szenario 2022–2025

Werte in Prozent, jeweils ohne → mit Filter.

| Markt | Regel | Nettorendite | Maximaler Rückgang |
|---|---|---:|---:|
| BTC | dynamisch | 124,47 → 94,04 | 32,65 → 32,65 |
| BTC | Stufen | 130,89 → 100,72 | 29,93 → 29,93 |
| ETH | dynamisch | 7,70 → −2,38 | 54,11 → 53,61 |
| ETH | Stufen | 7,25 → −2,88 | 51,30 → 50,71 |

## Verfahren

- Je Markt und Zeitraum separat 10.000 USD. Die bekannten historischen Tageskurse aus [Lauf 51116137425](https://github.com/Achi1984/meridian/actions/runs/51116137425) sind durch den SHA-256-Wert der Eingabe fixiert. Der Kursvorlauf bestimmt den Anfangszustand.
- Zwei aufeinanderfolgende Schlüsse oberhalb von 102 % oder unterhalb von 98 % des eigenen SMA200 bilden ein Signal. Jedes Paar zählt nur einmal, im Band endet die Zählung. [Dynamic](https://github.com/Achi1984/meridian/pull/2262) springt auf 100 % bzw. 25 %. [Steps](https://github.com/Achi1984/meridian/pull/2264) verschiebt die Quote um 25 Prozentpunkte zwischen 25 und 100 %. Ausführung zum UTC-Open t+2.
- Für jeden Krypto-Tag zählt ausschließlich der letzte gemeinsame SPY- und QQQ-Schluss mit Datum strikt vor diesem Tag, auch an Wochenenden. Liegen beide unter ihrem jeweiligen SMA200 inklusive dieses Schlusses, halbiert sich die Zielquote. Die Grundregel bleibt unabhängig vom Filter. Nur eine Änderung der kombinierten Zielquote löst eine Umschichtung aus.
- Je Seite in Basispunkten, berechnet auf den tatsächlich gehandelten Betrag inklusive Erstkauf und Schlussverkauf. Taker 20 Gebühr und 5 Ausführung, Stress 50 insgesamt, Maker 10 Gebühr und 2 Ausführung als optimistische Vollausführung. [OKX EWR Spot-only Regular](https://www.okx.com/en-eu/help/important-notice-upcoming-spot-fee-adjustment-eea) ist eine Szenariovorgabe für diese Rechnung, kein Nachweis damaliger oder persönlicher Kosten. Keine Zinsen, kein Kredit. Drawdown ab Startkapital auf Tagesschlussbasis nach Verkaufsreserve.
- Im Studienordner mit Python 3.12 und dem unveränderten Archiv 17572037400 als original.zip ausführen. Die einzelnen Spalten base und filter beschreiben ungefilterte und gefilterte Regel. Net und cost in USD, changes ohne Erstkauf und Schlussverkauf, delta_dd_pp in Prozentpunkten.

```sh
python -m unittest test_filter
python stock_filter.py original.zip
```
