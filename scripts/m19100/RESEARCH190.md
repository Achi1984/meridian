# M19.186–190 und RE01–05 · Was sich auf andere Märkte übertragen lässt

**Keine Aktivierung.** Der Börsenwechsel erklärt im gemeinsamen jüngeren Test nur 8,13 USDT Unterschied für die Rotation. Die frühere Schwäche bleibt auch beim Vergleich der Binance-Reihen sichtbar. Im externen Handelsjournal sind die typischen Ausstiegsbeträge erkennbar. Belastbare Einstiege und tatsächliche Ausführungsqualität fehlen.

[Vorabplan](https://github.com/Achi1984/meridian/issues/2757) · [140 Kontoläufe](scores190.csv) · [Signalabgleich](overlap190.csv) · [Beiträge](parts190.csv)

## M19.186–187 · Identischer Zeitraum und Signale

29.01.2024 bis einschließlich 30.11.2026 UTC, Teiljahre entsprechend gekürzt. Gegenüber M19.185 fehlen damit die ersten 20 Dezembertage 2026. Nur die fünf zusätzlichen Märkte ADA, DOGE, ETH, SOL und XRP wechseln die Börse. ALGO-Kern, BTC/ETH-Phasen, Startkapital von 1.000 USDT, Ausführungszeitpunkt und Positionslogik bleiben gleich. Gemeinsames Modellkonto ohne simulierten Kapitaltransfer oder Volatilitätsgrenze. Binance USD-M umfasst 350 geprüfte Monatsarchive, 511.200 Viertelstundenkerzen und 15.975 Funding-Zeitpunkte. Funding zum approximativen Markpreis der Kerzeneröffnung. Die Simulation unterstellt Ausführbarkeit zu modellierten Kosten.

Von 175 OKX- und 174 Binance-Signalen des variablen Anteils stimmen 173 in Zeitpunkt und Coin überein. An einem Termin unterscheidet sich der Coin, ein weiterer Termin kommt nur bei OKX vor. Normiert auf 500 USDT je Signal bringen die gleichen Trades bei Binance 1,72 USDT mehr, die abweichenden 9,88 USDT weniger. Die tatsächlichen Modellgrößen berücksichtigen die Gebührenreserve und den Kontostand.

## M19.188–190 · Gewinnquellen und Robustheit

14 Basispunkte je Seite inklusive modellierter Slippage plus Funding. Realisierter Drawdown ohne offene Verluste. Jeder Lauf startet separat. Top 5 nach UTC-Verkaufswoche bei unveränderter Positionsgröße entfernt.

| Variante | Netto USDT | Ohne Top 5 | Drawdown |
|---|---:|---:|---:|
| ALGO | 707,47 | 58,23 | 8,49 % |
| 50/50 OKX | 1.007,09 | 268,84 | 13,45 % |
| 50/50 Binance | 1.042,96 | 299,82 | 11,25 % |
| Rotation OKX | 1.244,43 | 501,65 | 12,71 % |
| Rotation Binance | 1.236,30 | 488,71 | 12,79 % |
| Rotation OKX 2026 bis November | 54,51 | −107,99 | 5,61 % |
| Rotation Binance 2026 bis November | 48,81 | −114,10 | 5,73 % |

Der ALGO-Anteil der Rotation liefert in beiden Gesamtläufen 356,36 USDT. Ausbrüche tragen 790,20 bzw. 796,82 USDT bei und die Seitwärtsregel 97,88 bzw. 83,13 USDT. 2026 verliert die Seitwärtsregel 27,78 bzw. 33,38 USDT. Auch bei halben Kosten bleiben die Gesamtgewinne nah beieinander (1.420,50 bzw. 1.411,65 USDT). Im [früheren Binance-Vergleich](early185.csv) 2022–23 erzielt die Rotation bei doppelten Kosten −267,79 USDT. Dieser Vergleich belegt keine Ursache für den Zeitunterschied. Beide Varianten verfehlen die bisherigen Hürden bereits beim Drawdown gegenüber ALGO.

## RE01–03 · Öffentliche Transaktionshistorie

[Quellen, Reproduktion und Grenzen](SOURCES190.md) · [Journalanalyse](public190.csv) · [Zeitstempel und Kosten](timing190.csv)

Im hypothetischen HunterBreakOut-Export entfallen 2026 bis 10. April 2.750 USD brutto auf 114 Trades mit identischen Zeitstempeln. Die übrigen 18 verlieren 700 USD. Identische Zeitstempel beweisen keinen Ausführungsfehler. Für die tatsächliche Abfolge wären feinere Kurse und Auftragszeiten erforderlich. Bei rein illustrativen Zusatzkosten von 10 oder 20 USD je abgeschlossenem Trade bleiben von 2.050 USD noch 730 bzw. −590 USD. Diese Diagnose wurde erst nach Sichtung ergänzt. Die Gewinn- und Verlustbeträge erlauben keine Vorhersage des Vorzeichens.

## RE04–05 · Eigenständige Kanalmodelle

Die [Turtle-Regeln](https://www.forexmrg.id/wp-content/uploads/2014/12/turtlerules.pdf) lieferten die Kanalperioden. Zwei eigenständige vereinfachte Long-Varianten verwenden den Schlusskurs über dem Hoch der vorangegangenen 20 bzw. 55 Tage und unter dem Tief der vorangegangenen 10 bzw. 20 Tage. Ausführung am Folgetag um 00:15 UTC. Kein Nachkauf, kein Hebel, je Markt ein eigenes Konto mit 1.000 USDT, offene Restposition am letzten Tag um 00:15 geschlossen. Kein Nachbau des NQ-Einstiegs. [Claude](https://github.com/Achi1984/meridian/issues/2758) und die lokale Implementierung stimmen bei 349 rohen Ereignissen in allen 20 Reihen überein. Die Referenz prüft keine Ausführung.

[40 Simulationen](channel190.csv) in Binance 2022–23 und OKX Januar 2024 bis November 2026. Bei jeder Kostenstufe sind 10 von 20 Läufen positiv. Nach Abzug der fünf besten Wochen sind alle 15 auswertbaren Läufe negativ. Fünf haben zu wenige aktive Wochen. Beispiel XRP 20/10 bei 14 Basispunkten auf OKX mit 13 Trades und +2.265,96 USDT, ohne die fünf besten Wochen −926,38 USDT. Die Wochenanalyse rechnet keine neuen Positionsgrößen und ist kein alternativer Kontoverlauf. Neun von zehn älteren Kombinationen enden mit einer erzwungenen Schließung.

## Reproduktion

Mit den M19.185-Archiven aus scripts/m19100 ausführen. Die externe Datei wird nur als Datenquelle gelesen. Der Lauf prüft die festgehaltene Prüfsumme. Die Sperre zum Jahreswechsel Wien bleibt unverändert.

```sh
python -c 'import bridge190 as b; b.acquire()'
python study190.py /tmp
python channel190.py /tmp
curl -fsSL "$(python -c 'import public190; print(public190.URL)')" -o /tmp/re190_external.json
python public190.py /tmp/re190_external.json
python timing190.py /tmp/re190_external.json
python -m unittest test_*190.py
PYTHONPATH=../../research/m19190_claude python cross190.py /tmp
```
