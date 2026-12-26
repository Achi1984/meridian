# M19.191–195 · Verlustphasen und unabhängiger Short

**Keine Aktivierung.** Der frühe Verlust konzentriert sich auf die Seitwärtsstrategie. Die Warnung überspringt zu viele profitable Trades. Der Short liefert im jüngeren Zeitraum trotz geringer Korrelation keinen verlässlichen Ausgleich.

[Vorabplan #2761](https://github.com/Achi1984/meridian/issues/2761) · [156 Kontoläufe](scores195.csv) · [Prüfmatrix](gates195.csv) · [RE06–10](SOURCES195.md)

## M19.191 · Woher der Verlust kommt

[Beiträge](parts195.csv) und [Coin-Auswertung](detail195.csv) bei 14 Basispunkten je Seite einschließlich modellierter Slippage plus Funding. Je Lauf 1.000 USDT, Kapitalgrenze und Buchung aus M19.180. Jedes Teilfenster startet separat. Beiträge in USDT.

| M19.183 | ALGO | Ausbruch | Seitwärts | Netto |
|---|---:|---:|---:|---:|
| Binance 2022 ab 29.01. | 55,88 | −127,62 | −72,88 | −144,62 |
| Binance 2023 | −15,35 | 82,52 | −197,02 | −129,84 |
| Binance 2022–23 | 42,95 | −67,25 | −243,49 | −267,79 |
| Binance 2024–Nov. 2026 | 356,36 | 796,82 | 83,13 | 1.236,30 |
| OKX 2024–Nov. 2026 | 356,36 | 790,20 | 97,88 | 1.244,43 |

2022 belasteten die Ausbrüche stärker, 2023 die Seitwärtseinstiege. Im kombinierten frühen Lauf verlor ADA seitwärts 230,03 USDT aus 20 Einstiegen. Später gewann derselbe Teil auf Binance 119,11 und auf OKX 65,35 USDT. Keine nachträgliche Coin-Auswahl. Nur der variable Anteil wechselt die Börse. Die jüngeren Läufe starten am 29.01.2024 und überlappen sich vollständig.

## M19.192 und M19.194 · Frühwarnung und Cash

Die Warnung summiert die Nettorenditen der in den vorigen 28 Tagen geschlossenen Satellitentrades. Verkäufe im Einstiegszeitpunkt zählen noch nicht. Die ungefilterte Reihe läuft weiter. Bei negativer Summe bleibt die zweite Hälfte frei. Keine Warnung bei leerem Verlauf. [Warnstatistik](warning195.csv) bei konstantem Nominalbetrag von 500 USDT pro Trade, getrennt vom tatsächlichen Modellkonto.

Früh hätte die Warnung 97 von 147 Einstiegen vermieden, davon 57 Verlierer. Die ausgelassenen Trades zusammen brachten normiert +136,71 USDT. Auf OKX waren es 48 von 175, darunter nur 14 Verlierer. Die ausgelassenen Trades brachten +230,13 USDT. Kein nachträglicher Schwellenwechsel.

## M19.193 · Eigenständiger Short

Nur bei bestätigter Bärenphase gemäß M19.127. Der letzte Tagesschluss muss unter allen 20 vorherigen Tagestiefs liegen. Kleinster Quotient aus Schluss und vorherigem Tief gewinnt, Gleichstand alphabetisch. 00:15 UTC am Folgetag, 24 Stunden, ohne Hebel, Funding mit Short-Vorzeichen. Eigenes Konto mit 1.000 USDT. M19.195 verwendet denselben Short ausschließlich im freien 50-Prozent-Anteil von M19.183. Keine Kombination mit der Warnung.

| Short einzeln | Trades | Netto | Ohne Top 5 | Realisierter Drawdown |
|---|---:|---:|---:|---:|
| Binance früh | 17 | 108,81 | −257,01 | 15,73 % |
| Binance später | 31 | −207,47 | −488,49 | 37,33 % |
| OKX später | 31 | −206,37 | −487,72 | 37,27 % |

[Wochenvergleich](joint195.csv) der zwei eigenständigen Konten nach UTC-Verkaufswoche. In der Vereinigung aktiver Wochen zählen inaktive Teile mit null. OKX ergibt bei 107 Wochen eine Korrelation von −0,017. In 42 Verlustwochen der Rotation trägt der Short zweimal positiv bei, einmal deckt er den Verlust vollständig. In vier Wochen verlieren beide. Früher half er in vier von 39 Verlustwochen. Summen beider Einzelkonten sind keine Simulation des gemeinsamen Kontos.

## M19.195 · Vergleich der gemeinsamen Konten

| Zeitraum | M19.183 | M19.194 Cash | M19.195 mit Short |
|---|---:|---:|---:|
| Binance früh | −267,79 | −318,71 | −227,00 |
| Binance später | 1.236,30 | 961,37 | 1.176,33 |
| OKX später | 1.244,43 | 1.013,96 | 1.185,00 |
| OKX 2026 bis November | 54,51 | 50,67 | 152,04 |

Im letzten Teilfenster steigt mit Short der realisierte Drawdown von 5,61 auf 12,73 %. Ohne die fünf besten Wochen sinkt der Rest von −107,99 auf −129,67 USDT. Der Wochenabzug verwendet unveränderte Positionsgrößen. Offene Verluste können den realisierten Drawdown übersteigen.

Beide Änderungen bestehen keine der 14 Prüfungen gegen die jeweilige Referenz. Die sieben überlappenden Fenster umfassen 2022–23 und je Börse 2024–25, 2026 bis November sowie den gemeinsamen jüngeren Zeitraum, jeweils zu 7 und 14 Basispunkten. Unveränderte Hürden aus study145.qualifies gegen ALGO, 50/50 und Rotation. Positiver Gewinn, mindestens 90 % des jeweiligen Gewinns, kein höherer Drawdown, besserer positiver Rest ohne eigene Top 5 und positiver Rest ohne Top 5 der Referenz.

## Kontrolle

78 Referenzläufe mit M19.185 und M19.190 abgeglichen. Die [Claude-Referenz](https://github.com/Achi1984/meridian/issues/2762) stimmt bei 441 Short-Entscheidungen und 2.524 Warnprüfungen einschließlich der Teilfenster überein. Das prüft die Auswahlregeln. Copilot-Zuweisung #2763 mit HTTP 403 abgewiesen, unabhängige Codex-Teilaufgaben abgeschlossen. Keine Änderungen an Betrieb oder Jahressperre.

Mit unveränderten M19.190-Archiven aus scripts/m19100 ausführen. Für die externen Journale siehe SOURCES195.md.

```sh
python study195.py /tmp
PYTHONPATH=../../research/m19195_claude python cross195.py /tmp
python -m unittest test_*195.py
```
