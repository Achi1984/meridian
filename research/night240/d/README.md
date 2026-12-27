# RE26–40 · Unabhängige Prüfung und Risikoausstiege

Refs #2778, Vorabfestlegung #2785. Keine Freigabe. Die [Auswahl und Quelleneinordnung RE26–30](https://github.com/Achi1984/meridian/blob/3aff244a881e6e4470019a4eb4692b1110757799/research/re2635/README.md) stammt aus #2777 / #2784. Dort sind Verzögerung, Kosten und Konzentration getestet, aber keine alternativen Risikoausstiege. Claude #2781 prüfte dort die Signale. Die neue Implementierung importiert keinen Code aus #2784.

## RE31–35 · Ergänzung

Netto in USDT bei 14 bp je Seite, 15 Minuten Verzögerung. BTC und ETH je 500, kein Umschichten, je Fenster Neustart. Alle 180 Zusatzfälle und 72 Kontrollen stehen in [re40.csv](re40.csv). Reihenfolge wie vorab festgelegt, keine Auswahl.

| Einzeländerung | EMA früh | EMA spät | HA früh | HA spät |
|---|---:|---:|---:|---:|
| Unverändert | −91,81 | −7,00 | −140,59 | +123,31 |
| RE31 halber Einsatz | −12,78 | +67,25 | −41,98 | +134,99 |
| RE32 keine Käufe nach erstem Nettoverlust je Coin | −28,00 | −46,05 | −28,00 | −41,56 |
| RE33 spätestens nach 7 Tagen verkaufen | −186,13 | −73,03 | −268,00 | −73,43 |
| RE34 Verlustschwelle −10 % | −88,48 | −9,31 | −137,43 | +120,62 |
| RE35 Gewinnschwelle +20 % | −117,57 | −324,49 | −191,04 | −241,35 |

RE31 halbiert bei jedem Kauf das verfügbare Kapital. Der HA-Drawdown sinkt von 44,24/39,26 auf 24,79/21,98 %. Frühes Netto bleibt negativ. RE33 ist ein im Voraus terminierter Verkauf am Open. RE34/35 prüfen den ersten geschlossenen 15-Minuten-Kurs relativ zum Einstiegspreis und verkaufen erst nach der jeweiligen Wartezeit am Open oder beim früheren regulären Exit. Keine Garantie des Schwellenpreises. Kein Wiedereinstieg bis zum nächsten Signal. earlier zählt vorgezogene Verkäufe. Keine der zehn Mix-Varianten besteht beide Fenster.

## RE36–40 · Nachweis

- RE36 Alle 122 lokalen Spotarchive stimmen per SHA-256 mit dem Manifest im angegebenen Commit überein. Eigenständige 4h-Aggregation, rekursive EMA und HA sowie Neuberechnung von DCA und Halten. Alle 1.152 Einzelabschlüsse stimmen in Zeit und PnL überein (Toleranz 0,0000001 USDT).
- RE37 UTC 29.01.2022 bis Ende 2023 und 29.01.2024 bis einschließlich 30.11.2026. Nur abgeschlossene 4h-Kerzen. Die bekannten fünf fehlenden 15m-Slots je Coin am 24.03.2023 bleiben leer. Innerhalb der Lücke ist kein Schwellenverlauf belegbar. Letzter Verkauf zum Schlusskurs, Zeitstempel an der rechten Fenstergrenze.
- RE38 Kaufbudget inklusive Gebühr, Verkauf nach Gebühr. 7 und 14 bp bei 15 Minuten sowie 14 bp bei 60 Minuten. Keine Fundingkosten bei Spot. HA spät sinkt bei 15 Minuten von +207,15 auf +123,31.
- RE39 Abzug von bis zu fünf positiven Trades bzw. ISO-Verkaufswochen wie in #2784, ohne Neuinvestition. HA spät bei 14 bp und 15 Minuten ohne beste Wochen −1.171,30. Das ist eine Konzentrationsdiagnose. Bei Halten und DCA fehlen fünf unabhängige Wochen.
- RE40 Alle 72 Referenzzeilen einschließlich 15m-Schluss-Drawdown ab 1.000, Anzahl, Netto und beider Abzüge innerhalb der Rundung. Keine unabhängige Zukunftsstichprobe, keine echten Fills, kein Nachweis der Katalogvollständigkeit. Der Vorabvergleich scheitert, keine Lockerung der M19-Hürden.

Im vorliegenden Verzeichnis mit Python 3.11+, pandas 2.2 und NumPy ausführen. REF enthält manifest.csv, scores.csv und trades.csv aus research/re2635 von 3aff244a881e6e4470019a4eb4692b1110757799. Archive heißen spot- plus Manifestname. Kein Download.

```sh
python -m unittest -v test_replay
python replay.py "$REF" /tmp/m19205 /tmp/m193/cache
```
