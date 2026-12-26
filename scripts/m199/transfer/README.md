# M19.86 · Mehrjahresvergleich für die OI-Verlängerung

**Die Verlängerung half bei SOL und DOGE.** XRP, ADA und ETH schnitten mit festem Ausstieg besser ab. Bei 7 Basispunkten je Seite erreichten die fünf OI-Konten im Mittel −5,61 USDT, die Kontrollen +1,18 USDT. Bei doppelten Kosten waren es −66,23 gegenüber −62,78. Nach Abzug der drei größten Gewinne oder separat der fünf besten Wochen lag jedes OI-Konto unter null. 268 Rohsignale führten bei M19.64 zu 256 Abschlüssen mit 47 Verlängerungen.

Nettowerte in USDT bei 7 Basispunkten je Seite, außer in der Spalte 14 bp. Ausschlüsse je Markt auf dem OI-Konto.

| Markt | Signale | OI-Trades | Verlängert | Fest 4 h | M19.64 | 14 bp | Ohne Top 3 | Ohne Top 5 Wochen |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SOL | 32 | 32 | 6 | +207,63 | +256,57 | +211,47 | −28,27 | −122,13 |
| XRP | 54 | 53 | 4 | −157,19 | −251,52 | −305,32 | −389,89 | −415,05 |
| ADA | 84 | 81 | 15 | −214,67 | −278,15 | −355,89 | −416,19 | −459,98 |
| DOGE | 78 | 71 | 19 | +111,67 | +214,12 | +114,31 | −20,38 | −195,80 |
| ETH | 20 | 19 | 3 | +58,49 | +30,91 | +4,27 | −54,24 | −57,53 |

## Aufbau

Die vier Vergleichsmärkte aus [M19.46](../../m195/transfer/README.md) und die damalige ETH-Kontrolle haben durchgehende Zeitreihen vom 01.01.2024 bis einschließlich 20.12.2026 UTC. ENA beginnt später und bleibt außerhalb dieser gemeinsamen Stichprobe. Die fünf Märkte und Teile des Zeitraums waren aus früheren Untersuchungen bekannt. Der Vergleich ist explorativ und lässt sich nicht auf alle Altcoins übertragen.

Die [Ausgangsdaten](../../m195/transfer/panels.csv) liefern je Markt 104.160 abgeschlossene OKX-Viertelstunden, zugehörige Binance-Kerzen für Spot und Perpetual und 3.255 Fundingtermine. Nach 100 Kerzen Vorlauf wird die Long-Regel aus M19.64 unverändert angewandt. Die aggressive Kaufquote für die vorherige Viertelstunde muss am Binance-Perpetual über 50 % und am Spotmarkt höchstens bei 50 % liegen. Nur Signale mit kompletter Folgeperiode bis zum möglichen Ausstieg nach acht Stunden zählen. Die Regel und das Konto stammen aus [M19.73](../../m198/transfer/README.md).

- Für jedes Signal holen wir die ersten sechs bestätigten OKX-Minuten und prüfen Raster, Handel in der Einstiegsminute und Kursspanne gegen die Viertelstunde. Einstieg zum Open bei Signal +5 Minuten. Die Kontrolle verkauft bei Signal +240 Minuten.
- M19.64 hält bis +480, wenn der Schluss nach 240 Minuten sowohl über dem Einstieg als auch über dem Schluss nach 210 Minuten liegt und die offene Kontraktmenge des Binance-Perpetuals zwischen Signal −5 und Signal +235 Minuten gestiegen ist. Sonst Ausstieg wie bei der Kontrolle. Es gibt 268 bestätigte Einstiegskurse und 287 geprüfte Tagesarchive. Bei DOGE am 16.02.2024 fehlte der OI-Messpunkt um 16:55 UTC. Die Kursbedingung schloss die Verlängerung bereits aus (Schluss 0,08547 unter Einstieg 0,08734). Alle für Entscheidungen benötigten OI-Paare lagen vor. Es wurde kein Ersatzwert eingesetzt.
- Je Markt und Variante ein eigenes Konto mit 1.000 USDT, ein Platz, Einsatz maximal 1.000 USDT und höchstens verfügbares Guthaben. Signal bei belegtem Platz übersprungen. 7 oder 14 Basispunkte je Seite inklusive modellierter Slippage. OKX-Funding nach nominalem Abrechnungszeitpunkt wie M19.46, Einstieg ausgenommen, Ausstieg eingeschlossen. Tatsächlicher Datenempfang und Ausführung zum Open bleiben Modellannahmen.
- [Konten](accounts.csv) messen den maximalen Rückgang in Prozent bei Einstieg, nachfolgenden Viertelstundeneröffnungen und Abschluss. Intraminütige Risiken können höher sein. Eine zweite Abrechnung prüft jeden Nettoabschluss auf 0,00000001 USDT. [Jahresbeiträge](annual.csv) beziehen sich auf das UTC-Einstiegsjahr im durchlaufenden Konto. no3 und no5w entfernen separat drei beste positive Abschlüsse oder fünf beste positive ISO-Einstiegswochen der betrachteten Gruppe, ohne Kapital erneut zu verteilen. Jahresstresswerte lassen sich daher nicht addieren.

## Reproduktion

Vor dem Wiener Jahreswechsel 2026/27 aus diesem Verzeichnis mit Python 3 und NumPy. Die lokalen Eingaben unter /tmp/m195transfer und /tmp/m193 sind wie in M19.46 zu erzeugen. inputs.py verwendet bereits vorhandene Dateien aus /tmp/m198peer und ergänzt öffentliche OKX- und Binance-Abfragen unter /tmp/m199transfer. checksum.py prüft die veröffentlichten Binance-Prüfsummen. study.py kontrolliert zusätzlich den gemeinsamen Fingerabdruck der verwendeten Dateien gegen [sources.sha256](sources.sha256). Das vollständige Handelsjournal bleibt lokal.

```sh
python -B -m unittest -q
python -B inputs.py
python -B checksum.py
python -B study.py /tmp/m199out
for f in accounts.csv annual.csv sources.sha256; do cmp "$f" "/tmp/m199out/$f" || exit 1; done
```
