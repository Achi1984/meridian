# M19.201–205 · Hilft der Spot-Ausbruch in Verlustwochen?

**Keine Freigabe.** BTC senkte im jüngeren Mischkonto den realisierten Drawdown, zugleich sank der Gewinn deutlich. Die BTC-Strategie verlor in den Verlustwochen von ALGO und Rotation insgesamt Geld. Kein Spotmarkt blieb nach Weglassen der fünf stärksten Verkaufswochen in beiden Hauptzeiträumen positiv.

[Vorabplan #2769](https://github.com/Achi1984/meridian/issues/2769) · [144 Spotläufe](spot205.csv) · [312 Wochenvergleiche](joint205.csv) · [52 Mischkonten](portfolio205.csv) · [RE16–20](SOURCES205.md)

## M19.201 und 202 · Eigene Spotdaten

Binance Spot in USDT. Frühes Fenster vom 29.01.2022 bis Ende 2023, jüngeres vom 29.01.2024 bis einschließlich 30.11.2026. Startkapital 1.000 je Lauf. Tabelle bei 14 Basispunkten je Seite, einschließlich modellierter Slippage. Kein Funding im Spotanteil. Top 5 sind die fünf besten ISO-Verkaufswochen UTC, abgezogen bei unveränderter Positionsgröße. Die Folgewerte stellen keinen neuen Kontoverlauf dar.

| Coin | Früh netto | Früh ohne Top 5 | Später netto | Später ohne Top 5 | 2026 bis November netto |
|---|---:|---:|---:|---:|---:|
| [BTC](trades_BTC205.csv) | 447,09 | −218,92 | 234,24 | −453,33 | −21,62 |
| [ETH](trades_ETH205.csv) | 288,85 | −201,02 | 386,97 | −379,11 | −60,50 |
| [SOL](trades_SOL205.csv) | 689,86 | 71,54 | 405,16 | −217,60 | 98,81 |
| [ADA](trades_ADA205.csv) | 303,17 | −371,38 | 259,60 | −309,59 | 24,26 |
| [DOGE](trades_DOGE205.csv) | 145,50 | −330,15 | 955,83 | 88,11 | 24,48 |
| [XRP](trades_XRP205.csv) | −338,65 | −542,99 | 518,56 | −537,22 | 116,71 |

Langposition bei Schluss über den vorigen 20 Vierstunden-Schlusskursen und EMA200. Verkauf am Tief der letzten zehn Schlusskurse einschließlich aktuellem Schluss, 8 % unter dem höchsten Schluss seit Signal oder bei 15 % Rückgang vom bisherigen Kontohöchststand. Nach einer Pause erst unter, dann über EMA200 schließen. Bei Wiederfreigabe gilt die normale Ausbruchsregel. ATR14 nach Wilder, Ziel 1 % des begrenzten Kapitals je ATR. Kein garantierter Maximalverlust. Abrechnung mit 7 und 14 Basispunkten je Seite, reale Orderbuchtiefe, Mindestlose und Latenz nicht gemessen.

Jedes Signal verwendet abgeschlossene Kerzen. Der Modellkurs ist die Viertelstunden-Eröffnung 15 Minuten nach Signal. Restpositionen schließen zur letzten Viertelstunden-Eröffnung. Je Lauf maximal das kleinere von verfügbarem Kapital und Startkapital einschließlich Gebührenreserve. Der frühere RE12-Nachbau hatte andere Zeiträume, reinvestierte Gewinne und handelte am Signalschluss. Die Ergebnisse sind deshalb nicht direkt vergleichbar.

## M19.203 · Verlustwochen der Rotation

Zwei getrennte Konten mit je 1.000 USDT. Die Rotation umfasst den ALGO-Kern und im jüngeren Beispiel die fünf variablen OKX-Märkte. Auswertung über alle 42 Wochen mit realisiertem Verlust der Rotation. Die letzte Spalte ist eine ergänzende Diagnose nach Sichtung der Ergebnisse. Sie entfernt die eigenen fünf besten Wochen des jeweiligen Spotkontos aus dem Vergleich, soweit sie in die 42 Wochen fallen.

| Spot | Positive Beiträge | Voller Ausgleich | Netto in Verlustwochen | Ohne eigene Top 5 |
|---|---:|---:|---:|---:|
| BTC | 7 | 5 | −35,62 | −218,80 |
| ETH | 7 | 5 | 189,60 | −81,04 |
| SOL | 11 | 9 | 237,76 | −115,00 |
| ADA | 6 | 5 | 16,34 | 16,34 |
| DOGE | 8 | 5 | 338,74 | 123,79 |
| XRP | 6 | 4 | 84,46 | −309,22 |

[Zusatzdiagnose](stress205.csv). Im früheren Fenster waren alle sechs Beiträge nach dem gleichen Abzug negativ, DOGE bei −47,07 USDT. Kein nachträglicher Austausch des vorab gewählten BTC-Anteils. In 24 Verlustwochen des jüngeren ALGO-Kontos half BTC zweimal und verlor insgesamt 284,66 USDT. Wochenkorrelation BTC zu ALGO 0,110 und zur Rotation 0,336. Korrelation über die Vereinigung aktiver Wochen, ohne Verkauf zählt null. Diese Methode erfasst keine Veränderungen offener Positionen. In joint205.csv stehen die historischen Feldnamen short_loss und short_on_base_loss für den jeweils zweiten, hier ausschließlich long gehandelten Spotanteil.

## M19.204 · Größe und Pause

BTC im jüngeren Fenster, doppelte Kosten. Der bewertete Drawdown berücksichtigt Vierstunden-Schlusskurse sowie Ausführungen. Zwischenzeitliche Tiefs sind möglich.

| ATR-Größe | Pause | Netto | Bewerteter Drawdown | Ohne Top 5 |
|---|---|---:|---:|---:|
| Ja | Ja | 234,24 | 18,13 % | −453,33 |
| Nein | Ja | 193,02 | 27,22 % | −590,32 |
| Ja | Nein | 228,84 | 18,51 % | −458,73 |
| Nein | Nein | 204,43 | 26,50 % | −578,91 |

Ohne ATR wird das verfügbare Budget vollständig investiert. Ohne Pause entfällt auch der zugehörige Zwangsverkauf. Bei aktiver Pause verringerte die ATR-Größe den bewerteten Drawdown um 9,09 Prozentpunkte. Der separate Beitrag der Pause war bei aktiver ATR-Größe klein.

## M19.205 · Getrennte Budgets

Je 500 USDT für BTC und Referenz, ohne Transfers oder Umschichtung. Gleiche Kapitalgrenzen, unterschiedliche Markt- und Volatilitätsrisiken. Die halbe ALGO-Rechnung berücksichtigt Stückelung und Teilverkäufe. Nur realisierter Drawdown ist für beide Seiten vergleichbar.

| Jüngeres Konto | Netto | Ohne Top 5 | Realisierter Drawdown |
|---|---:|---:|---:|
| ALGO | 707,47 | 58,23 | 8,49 % |
| ALGO + BTC | 470,63 | −5,37 | 6,04 % |
| Rotation OKX | 1.244,43 | 501,65 | 12,71 % |
| Rotation OKX + BTC | 738,71 | 124,92 | 8,81 % |

Früh dreht die Rotation mit BTC von −267,79 auf +89,49 USDT, nach Abzug der besten Wochen verbleiben −276,00. Kein Mischkonto erfüllt alle bisherigen Hürden gegenüber seiner jeweiligen Ausgangsstrategie. Fenster und Börsen sind überlappende Auswertungen.

## Daten und Reproduktion

360 Monatsarchive mit Viertelstunden und 12 Tagesarchive mit Vierstundenkerzen per SHA-256 geprüft. Dezember 2021 dient der Vorlaufzeit. Am 24.12.2021 gab es unregelmäßige Kerzenzeiten, am 24.03.2023 je Markt fünf leere und fünf fehlende Viertelstunden. Die betroffenen Vierstundenkerzen wurden direkt aus dem offiziellen Archiv übernommen. Keine künstlichen Ausführungskurse. Beim Weglassen des unvollständigen Blocks statt der Archivkorrektur beträgt das frühe BTC-Ergebnis +447,13 statt +447,09. Die [Claude-Referenz](https://github.com/Achi1984/meridian/issues/2770) bestätigte EMA, ATR und Kanalentscheidungen für 65.736 Kerzen. Kein unabhängiger Nachweis der realen Ausführung. GitHub verweigerte die Copilot-Zuweisung #2771 mit HTTP 403. Separate Codex-Arbeiten zu Daten, Referenzkonten und externen Strategien.

Im Verzeichnis scripts/m19100 mit der eingefrorenen M19.195-Datenbasis ausführen. controls205.py erzeugt die zusätzliche lokale Kontrollreihe für die ergänzende Wochenanalyse.

```sh
python -c 'import panel205; panel205.acquire()'
python study205.py /tmp
PYTHONPATH=../../research/m19205_claude python cross205.py /tmp
python controls205.py
python stress205.py /tmp/controls205.json
python external205.py /tmp
python -m unittest test_*205.py
```
