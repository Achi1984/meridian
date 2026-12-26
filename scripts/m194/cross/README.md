# M19.30 · Übertragung auf Altcoins

[Konten](paths.csv) · [Paarvergleich](summary.csv) · [Datenabdeckung](coverage.csv)

MQ11 Long auf OKX mit 240 Minuten Haltedauer über den gemeinsamen Ausschnitt 22.10.–20.12.2026 UTC. Der Filter verlangt in der letzten abgeschlossenen Viertelstunde auf Binance mehr als 50 % aggressives Kaufvolumen im USDT-Perpetual und höchstens 50 % am USDT-Spotmarkt. Beide Basisvolumina müssen positiv sein. Das 15-Minuten-Zeitfenster endet am modellierten Einstieg. Latenz, Orderbuchtiefe und Ausführbarkeit sind offen.

Jeder Markt und jede Variante erhält 1.000 USDT Startkapital. Ein Platz je Konto. Der Filter wirkt vor der Belegung. Ein späteres Signal kann dadurch frei werden. Der Simulator aus M19.10 erhält die gefilterte Liste statt der unveränderten Liste. Der vorherige Zustand wird nach jedem Aufruf wiederhergestellt. Die Basispfade werden gegen M19.10 auf Signale, Abschlüsse, Netto, Rückgang und Netto ohne die drei größten Gewinne geprüft. Kosten je Seite 7 bzw. 14 Basispunkte mit Funding auf den historischen Terminen. Bei no3 und no5w entfallen nur die größten positiven Beiträge ohne Neubelegung. Wochen richten sich nach dem ISO-Einstiegstag in UTC.

## Ergebnisse

41 der 47 OKX-Märkte haben zwei passende Binance-Reihen. Für CRO, OKB und PI fehlten bereits in M19.10 vollständige Perpetual-Daten. Für CC, VVV und LIT fehlten passende Spot-Monatsarchive. Alle 82 Basispfade der 41 übrigen Märkte reproduzierten M19.10. Von 39 Vergleichsmärkten lagen 32 in beiden Binance-Märkten durchgehend über der Umsatzschwelle, 34 erfüllten sie an allen MQ11-Rohsignalen.

| 39 Vergleichsmärkte | Abschlüsse | Positiv | Median netto USDT | Positiv ohne Top 3 |
|---|---:|---:|---:|---:|
| Basis | 1.266 | 19 | −3,10 | 4 |
| Kaufdruck | 201 | 17 | −0,51 | 2 |
| Basis bei doppelten Kosten | 1.266 | 12 | −51,91 | 3 |
| Kaufdruck bei doppelten Kosten | 201 | 17 | −9,54 | 1 |

Bei regulären Kosten verbesserte der Filter 20 Ergebnisse, 19 verschlechterten sich. SHIB und XRP hatten keine passenden Einstiege. Bei doppelten Kosten schnitten 27 Märkte besser ab als die Basis, aber ohne drei größte Gewinne blieb nur ONDO mit +3,88 USDT aus einem Pfad mit insgesamt fünf Abschlüssen positiv. Ohne die fünf besten Wochen lag kein gefilterter Markt im Plus. Die 60 Tage enthalten nur wenige Wochen, der Test entfernt daher oft den Großteil der positiven Beiträge.

Die zusätzliche Umsatzbedingung reduzierte die Zahl gefilterter Abschlüsse auf 195. 19 von 39 Konten waren positiv, der Median lag bei null. Diese kurze Stichprobe belegt keine robuste Übertragbarkeit.

## Interpretation

Der Paarvergleich schließt ALGO als Ausgangsmarkt und BTC aus. Konten ohne Abschlüsse tragen null bei, active zählt Märkte mit mindestens einem Abschluss. better und worse vergleichen innerhalb derselben Liquiditätsanforderung und Kostengruppe mit dem jeweiligen Basiskonto. median_delta ist der Median der paarweisen Differenzen in USDT. Unterschiede in der Anzahl der Trades beeinflussen den Vergleich, insbesondere bei höheren Kosten. Der nach früheren Projekten ausgewählte kurze Ausschnitt ist keine unabhängige Bestätigung.

Für liquid_base und liquid_pressure gelten vor jedem Einstieg mindestens 1 Mio. USDT Quote-Umsatz in den vorherigen 96 Kerzen **je** Binance-Markt. Das maximale Einstiegsnominal beträgt dann höchstens 0,1 % dieses Umsatzes. Diese vor dem Ergebnis festgelegte Zusatzprüfung beschreibt Liquidität auf Binance. Sie belegt keine Ausführung auf OKX. Die Minima in coverage.csv über den gesamten Zeitraum oder an allen Basissignalen dienen nur der Dokumentation und sind keine rückwirkenden Auswahlfilter.

## Reproduktion

Python 3.12 vor dem 01.01.2027 in Wien, curl, aus diesem Verzeichnis. /tmp/m19.zip ist das bestehende GitHub-Artefakt 17409008188. /tmp/bvol enthält die Binance-Perpetual-ZIPs aus M19.10. PEPE und SHIB verwenden am Futures-Markt den Faktor 1000, der sich bei der Kaufquote herauskürzt. Die Symbolzuordnung folgt den USDT-Tickern. Für Spot nutzen wir [Binance Vision](https://data.binance.vision/). Marktweise Prüfsumme über die verketteten binären SHA-256-Werte der Monatsarchive Oktober und November und der Tagesarchive 1.–20. Dezember in Datumsreihenfolge. Der Wiederholungslauf prüft die Identität der Dateien gegen coverage.csv. Für Spot wurden keine separaten Anbieterprüfsummen abgeglichen.

```sh
python fetch.py /tmp/cross4
python transfer.py /tmp/m19.zip /tmp/bvol /tmp/cross4 /tmp/cross4-replay
python -B -m unittest -q
```
