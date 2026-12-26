# M19.206–210 · Wie unabhängig sind die Gewinne?

**Keine Freigabe.** Die sechs Trendmodelle verdienen häufig gleichzeitig. Die ATR-Begrenzung reduziert den realisierten Drawdown, kostet aber in den späteren Zeiträumen viel Gewinn. Keine der 16 Änderungen erfüllt alle bisherigen Hürden.

[Vorabplan #2773](https://github.com/Achi1984/meridian/issues/2773) · [520 Kontoläufe](scores210.csv) · [Prüfmatrix](gates210.csv) · [Gewinnwochen](CLUSTERS210.md) · [RE21–25](SOURCES210.md)

## M19.206 · ATR auf bestehende Kandidaten übertragen

Je Konto 1.000 USDT, 7 oder 14 Basispunkte je Seite inklusive modellierter Slippage, bei Perpetuals zusätzlich Funding. Früh 29.01.2022 bis Ende 2023, später 29.01.2024 bis 30.11.2026. Nur der variable Teil der Rotation wechselt zwischen OKX und Binance. Die vier Referenzen sind ALGO M19.153, ALGO mit Ausbruch zu gleichen Teilen, Rotation M19.183 und der Marktbreitenfilter M19.198. Beispiel bei doppelten Kosten mit OKX im späteren Zeitraum. Beträge in USDT. Drawdown aus Verkäufen.

| Konto | Früh bisher | Früh ATR | Später bisher | Später ATR | Drawdown bisher | Drawdown ATR |
|---|---:|---:|---:|---:|---:|---:|
| ALGO | 100,38 | 51,91 | 707,47 | 153,97 | 8,49 % | 2,93 % |
| Rotation | −267,79 | −153,09 | 1.244,43 | 341,65 | 12,71 % | 5,65 % |
| Marktbreite | −81,15 | 22,10 | 1.165,17 | 335,73 | 10,23 % | 2,28 % |

Je Signal gilt der letzte zum UTC-Tagesbeginn abgeschlossene Vierstundenwert von ATR14 geteilt durch den Schlusskurs auf Binance Spot. Das Kontobudget je ATR beträgt 1 % des kleineren Betrags aus realisiertem Kapital und Startkapital, anteilig je Platz. Bestehende Positionen belegen Budget bis zur Abrechnung. Die doppelte Übergabe des Volatilitätswertes an die unveränderte 2-Prozent-Rechnung in M19.180 entspricht algebraisch 1 %. Das ist eine Größenbegrenzung und keine Verlustgarantie. Cross-Venue-Basisrisiko, Marktbewegungen zwischen Abrechnungen, reale Liquidität und Spreads bleiben offen.

## M19.207 · Profitieren DOGE oder SOL von Verlustwochen?

[168 Vergleiche](joint210.csv) mit separaten Konten von je 1.000 USDT. Die Wochen richten sich nach dem ISO-Verkaufsdatum in UTC. Der jüngere ATR-Rotationslauf hatte 42 Verlustwochen, der frühe 38. Die Spalten zeigen die positiven Beiträge und den Saldo **aller** Verlustwochen. Der zweite Saldo lässt die jeweils fünf besten Wochen des Trendkontos aus.

| Trend | Früh positiv | Früh Saldo | Früh ohne Top 5 | Später positiv | Später Saldo | Später ohne Top 5 |
|---|---:|---:|---:|---:|---:|---:|
| DOGE | 8 | 150,25 | −38,83 | 8 | 338,74 | 123,79 |
| SOL | 5 | 256,85 | −121,79 | 11 | 237,76 | −115,00 |
| Sechs Coins | 9 | 95,61 | −62,71 | 10 | 138,55 | −52,81 |

Die vollständige Datei enthält alle sechs Einzelmärkte und den Korb. Die historischen Spaltennamen short_loss und short_on_base_loss bezeichnen den zweiten, hier long gehandelten Teil. DOGE und SOL wurden wegen früherer Ergebnisse herausgegriffen. Die erneute Auswertung derselben Daten liefert keine unabhängige Bestätigung.

## M19.208 und 209 · Gemeinsame Ausbrüche

Sechs getrennte Teilkonten mit je einem Sechstel, kein Nachschießen oder Umschichten. Die anteilige Skalierung ist bei der Spot-Simulation ohne Mindestlose linear. Die fünf besten Einzelgeschäfte, Einstiegswochen und Verkaufswochen werden jeweils separat entfernt. Die übrigen Größen bleiben unverändert.

| Korb | Netto | Ohne 5 Trades | Ohne 5 Einstiegswochen | Ohne 5 Verkaufswochen | Ohne 5 Bewertungswochen |
|---|---:|---:|---:|---:|---:|
| Früh | 255,97 | 88,11 | −132,53 | −38,77 | −121,43 |
| Später | 460,06 | 212,52 | −180,27 | −80,78 | −188,55 |

Die letzte Spalte ist eine ergänzende Kontrolle mit [offenen Positionen](marked210.csv). Zu jedem verfügbaren 15-Minuten-Open werden Kaufkosten und aktuelle Kursänderung erfasst, die Verkaufsgebühr erst beim Verkauf. Die Wochen enthalten Wertänderungen, auch wenn kein Trade geschlossen wurde. Das berücksichtigt keine Tiefs zwischen zwei Kursen. Im späteren Lauf waren zu 16,09 % der Zeitpunkte mindestens vier Coins gleichzeitig investiert. Der gemessene Drawdown steigt von 8,52 % realisiert auf 11,56 % bewertet. Keine Kurse während der Handelslücke erfunden.

## M19.210 · Vergleich bei geteiltem Risikobudget

Je 500 USDT für den ATR-begrenzten Ausgangskandidaten und den Trendteil. Beim Korb teilt sich der Trendteil nochmals gleichmäßig. ALGO-Stückelung und Teilverkäufe werden bei 500 USDT neu berechnet. Gleiche Zielbudgets pro ATR ergeben keine identischen Verlustrisiken. Die Trendmodelle nutzen den aktuellen abgeschlossenen Signalbalken, die bestehenden Kandidaten den letzten Vierstundenwert zum Tagesbeginn. Die ETH-, ADA-, XRP- und BTC-Einzelbeiträge werden diagnostisch geprüft, ohne nachträgliche Auswahl neuer Kombinationen.

| Rotation mit Ergänzung | Früh netto | Früh ohne Top 5 | Später netto | Später ohne Top 5 | Später realisierter Drawdown |
|---|---:|---:|---:|---:|---:|
| ATR allein | −153,09 | −265,80 | 341,65 | 116,98 | 5,65 % |
| ATR + DOGE | −4,02 | −249,35 | 648,10 | 142,59 | 5,80 % |
| ATR + SOL | 268,16 | −49,90 | 372,77 | 19,44 | 4,89 % |
| ATR + Korb | 51,22 | −122,60 | 400,22 | 59,78 | 4,85 % |

Die 14 Hürden vergleichen zwei Kostenstufen und sieben überlappende Fenster. Erforderlich sind positiver Gewinn, mindestens 90 % des Referenzgewinns, kein höherer realisierter Drawdown sowie ein positiver, besserer Rest ohne eigene Top 5 und positiver Rest ohne Referenz-Top 5. Referenzen sind ALGO, Rotation, jeweiliges Ausgangskonto und bei Mischungen das ATR-Konto.

## Zusatzprüfung · Gleitende Zwölfmonatsfenster

[2.320 Auswertungen](windows210.csv) in [frühen](rolling_early210.csv) und späteren [Binance](rolling_Binance210.csv)- und [OKX](rolling_OKX210.csv)-Perioden. Jeweils volle Kalendermonate, monatlich versetzt, ohne Neustart der Konten. Verkäufe können aus früher eröffneten Positionen stammen. Die Fenster überlappen und stellen keine unabhängigen Vorwärtstests dar.

Die ursprüngliche Rotation auf OKX blieb ohne die fünf besten Verkaufswochen in 19 von 23 späteren Fenstern positiv. Mit ATR waren es 14, mit ATR und DOGE sieben, mit SOL keines und mit dem Korb fünf. Im frühen Zeitraum waren es für Rotation und ATR-Rotation jeweils null von zwölf. Ein positiver Gesamtzeitraum kann diese Schwäche verdecken.

## Reproduktion

Mit den Archiven von M19.205 im Verzeichnis scripts/m19100 ausführen. Die neuen ALGO-Daten umfassen 62 geprüfte Archive. Die eingefrorene ATR-Rechnung startet mit der ersten True Range. Die [Claude-Referenz](https://github.com/Achi1984/meridian/issues/2774) verwendet das erste 14er-Mittel. Nach dem Vorlauf stimmen 74.221 Werte innerhalb der numerischen Toleranz überein. Alle begrenzten Budgetberechnungen wurden zusätzlich verglichen. 104 Ausgangskonten und 96 Trendkonten wurden abgeglichen. Der Copilot-Auftrag #2775 scheiterte bei der Zuweisung mit HTTP 403. Separate Codex-Arbeiten zu Daten, Clustern und externen Modellen. Kein Deployment, keine Daten aus 2027.

```sh
python volatility210.py
python study210.py /tmp
PYTHONPATH=../../research/m19210_claude python cross210.py /tmp
python clusters210.py
python marked210.py /tmp
python -m unittest test_*210.py
```
