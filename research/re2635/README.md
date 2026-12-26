# RE26–35 · Vergleich öffentlicher Strategien

**Keine Freigabe.** Beide neuen Ansätze scheitern bereits an einer negativen Periode. Änderungen an M19, Bots und Infrastruktur sind ausgeschlossen. Als Beitrag zu [#2778](https://github.com/Achi1984/meridian/issues/2778) auf Basis von [#2776](https://github.com/Achi1984/meridian/pull/2776) isoliert entwickelt. [Vorabplan](PLAN.md) im Commit 8e66722.

## RE26–30 · Auswahl und Replikation

[187 Systeme, 24 Bot-Einträge und drei Quelltextprüfungen](catalog.md). Der Vergleichskatalog stimmt in den Stückzahlen mit dem Screenshot überein. Unbekannt bleibt, ob alle Einträge identisch sind. Die beiden ausgewählten Grundideen lassen sich mit Spotkerzen testen. Kein Originalbot wurde ausgeführt. HA adaptiert den Einstieg aus Strategy001 auf 4h und vereinheitlicht den Ausstieg mit der EMA-Kontrolle. DCA übernimmt aus OctoBot nur das Prinzip des regelmäßigen Kaufens. DCA investiert vorhandenes Kapital über zwölf Monate, es fließt kein Geld nach.

## RE31–35 · Ergebnisse

BTC und ETH je 500 USDT ohne Umschichtung. Netto in USDT bei 14 bp je Seite, 15 Minuten Verzögerung. Drawdown aus 15-Minuten-Schlusswerten einschließlich offener Positionen. Früh vom 29.01.2022 bis 31.12.2023, spät vom 29.01.2024 bis 30.11.2026 UTC. Getrennte Konten je Zeitfenster.

| Regel | Früh | Spät | Max. Drawdown früh / spät | Abschlüsse früh / spät |
|---|---:|---:|---:|---:|
| Halten | −1,33 | +77,70 | 68,96 / 60,42 % | 2 / 2 |
| EMA allein | −91,81 | −7,00 | 44,41 / 40,53 % | 80 / 117 |
| EMA und HA | −140,59 | +123,31 | 44,24 / 39,26 % | 76 / 103 |
| DCA | +533,94 | −269,30 | 36,95 / 60,81 % | 2 / 2 |

- **RE31** Bei 60 Minuten Wartezeit und 14 bp liefert HA −144,18 und +153,90. Bei 15 Minuten und 7 bp sind es −93,98 und +207,15. Kosten sind Annahmen. Die Modelle messen keine Spreads, Markttiefe, Teilausführungen oder tatsächliche Latenz. Keine Maker-Fills unterstellt.
- **RE32** 122 monatliche Binance-Spotarchive mit SHA-256 gegen die Begleitdateien geprüft. [Manifest](manifest.csv). Am 24.03.2023 fehlen je fünf 15-Minuten-Kerzen von 12:45 bis 13:45 UTC. Keine erfundenen Kurse. Die 4h-Aggregation verwendet vorhandene Trades. Abgleich der betroffenen Kerze mit dem Binance-Tagesarchiv 4h ergab identische Schlusskurse, Abweichungen bis 0,01 USDT bei Open bzw. High. Eine fehlende Ausführung entfällt. Alle übrigen Rasterpunkte geprüft.
- **RE33** Keine Parametersuche. Gleiche Regeln, getrennte Zeiträume, Prefix-Test und unabhängige Wochenrechnung. Spätes HA-Ergebnis ohne die fünf besten Trades −923,90, ohne die fünf besten UTC-Ausstiegswochen −1.171,30 USDT. Beide Diagnosen entfernen positive Beiträge aus der unveränderten Rechnung. Der zweite Wert unter −1.000 ist kein simulierter Kontostand. Bei DCA und Halten fehlen ausreichend unabhängige Verkäufe. Die vielfach untersuchte Historie liefert keine unabhängige Bestätigung.
- **RE34** Zwei getrennte Kapitalhälften, Gewinne werden nur innerhalb der jeweiligen Hälfte wiederangelegt. Deshalb weichen Gewichte später von 50/50 ab. Mix zählt beide Verkaufsreihen, gemeinsame Wochen werden zusammen abgezogen.
- **RE35** [Rangliste](rank.csv) nach schwächerer Periode bei doppelten Kosten, [72 Szenarien](scores.csv), [Journal der Einzelkonten](trades.csv). Werte in USDT außer Prozentspalten. min_ bezeichnet Minima über alle Szenarien je Modell und Markt. screen ist nur eine lokale Mindesthürde. EMA und Halten dienen als Kontrollen. Keine nachträgliche Auswahl des besten Coins. Kein Ersatz der M19-Freigaberegeln.

## Reproduktion

Im Verzeichnis research/re2635 mit Python 3.11+, pandas 2.2 und NumPy zuerst `python study.py --download` für die begrenzten Monatsarchive oder `python study.py` mit vorhandenem Cache aus M19 ausführen. Anschließend `python -m unittest -q`. Das generierte Manifest mit dem Commit vergleichen. Datenende fest auf November 2026 begrenzt. Tests verwenden nur synthetische Grenzwerte und das eingefrorene Journal. Keine Schlüssel nötig.

## Gegenprüfung

[Claude #2781](https://github.com/Achi1984/meridian/issues/2781), [Lauf 52024652402](https://github.com/Achi1984/meridian/actions/runs/52024652402), Artefakt 17942440176. signals.py und test_signals.py aus dem Patch in dieses isolierte Verzeichnis übernommen. `python compare.py` vergleicht alle drei Signalfelder auf 11.136 Kerzen je Coin. Keine Abweichung. Claude prüfte die Signalregel, nicht die Gesamtrendite. 14 Tests bestanden, davon acht von Claude. Zweiter Lauf ergab bytegleiche CSVs. GitHub lehnte die Copilot-Zuweisung #2782 mit HTTP 403 ab. Der lokale Test test_all_ledgers prüft alle 72 Summen und Konzentrationswerte mit separater pandas-Gruppierung.
