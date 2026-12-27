# RE51–55 · Haltedauer, Ausführung und Übertragung auf andere Märkte

**Keine Freigabe.** Nach 30 Minuten ist die ursprüngliche Handelsidee in beiden Perioden brutto positiv, aber bereits 7 Basispunkte je Seite sind zu teuer. Eine frühere Schwelle erzeugt viel mehr Fehlalarme. Die Aktienindizes sind im späteren Datensatz interessant, verlieren jedoch ihren Vorteil ohne die fünf besten Trades oder bei drei Basispunkten je Seite.

[Vorabplan](PLAN.md) im Commit 863ee2c, [ergänzter Tarif vor dem ersten Ergebnis](FEES.md) in bf0ba8c. [Spotkosten mit Orderbuchtiefe](crypto.md) · [Aktien und ETFs](stocks.md) · [Indizes, Gold, FX und Futures](markets.md)

## RE51 · Wann aussteigen?

Start je 1.000 USDT, sechs getrennte Anteile mit Wiederanlage. Früh vom 29.01.2022 bis 31.12.2023, spät vom 29.01.2024 bis 30.11.2026 UTC. Gleiche 1.393 und 1.742 Spot-Signale wie in #2798, Einstieg nach 15 Minuten, 75 Minuten Sperre vom Signal auch bei kürzerer Haltung. Fünfminütige Binance-Kerzen. Die Ergebnisse enthalten modellierte Kosten pro Seite und sind keine Kontostände eines Brokers.

| Halten | Früh brutto | Früh netto 7 bp | Spät brutto | Spät netto 7 bp |
|---|---:|---:|---:|---:|
| 5 min | −21,29 | −276,44 | −57,96 | −347,11 |
| 15 min | +91,35 | −211,04 | +35,91 | −286,84 |
| 30 min | +194,30 | −138,81 | +127,70 | −236,52 |
| 60 min | +101,92 | −203,46 | +78,47 | −253,20 |

Im Hauptvergleich mindert die kürzere Haltedauer den Verlust um 64,66 und 16,67 USDT. Das Bruttoergebnis hier entspricht einer eigenständigen Wiederanlage ohne Kosten. In RE46 wurden Beiträge mit den tatsächlichen simulierten Mengen des kostenbelasteten 60-Minuten-Kontos berechnet. Deshalb unterscheiden sich die Bruttozahlen. Die Nettowerte für 60 Minuten bei 7 und 14 bp stimmen je Markt mit #2794 überein.

## RE52 · Früherkennung

[Bestätigungen](pre.csv). 8.493 eigenständige Einstiege bei einer Schwelle von 2 %. Davon waren 1.924 bereits beim Signal über der 3-%-Schwelle, 1.364 erreichten die Bestätigung erst in den folgenden 60 Minuten und 5.205 blieben ohne Bestätigung. Diese spätere Einteilung beeinflusst keinen Einstieg. Bei 7 bp und 30 Minuten Haltedauer −522,92 und −638,88 USDT. Keine nachträgliche Auswahl aus den Teilgruppen.

## RE53 · Was Maker-Orders ändern

Das Kauflimit liegt 5 bp unter dem letzten verfügbaren Schluss vor geplantem Einstieg, das Verkaufslimit 5 bp über dem entsprechenden Schluss nach 30 Minuten. Im nächsten 5-Minuten-Intervall muss der Kurs das Limit strikt durchhandeln. Bereits gekreuzte oder exakt am Limit eröffnete Kerzen zählen nicht. Kein Kauf per Marktorder bei verpasstem Einstieg. Verkauf der Restmenge zum nächsten Open mit Taker-Kosten. Zeitangabe ab geplantem Einstieg. Innerhalb der Kerze bleibt die Ausführungszeit unbekannt.

Von 1.393 bzw. 1.742 Signalen erfüllen 1.212 bzw. 1.530 das Kaufkriterium. Bei 1.055 bzw. 1.342 davon ist auch das Verkaufskriterium erfüllt. Das sind hypothetische Ausführungen. Weder Warteschlangenposition noch Orderlatenz, Tick-Rundung, Gegenvolumen oder tatsächliche Teilausführungen lassen sich aus Kerzen ableiten. Deshalb bleibt RE53 eine Sensitivitätsanalyse.

| Maker / Taker inklusive Modellaufschlag in bp | Anteil je Maker-Order | Früh netto | Spät netto |
|---|---:|---:|---:|
| 8 / 12 | 100 % | −185,19 | −337,94 |
| 8 / 12 | 50 % | −121,94 | −198,90 |
| 16 / 24 | 100 % | −396,49 | −526,21 |
| 16 / 24 | 50 % | −261,01 | −349,00 |
| 0 / 11 | 100 % | +105,92 | −63,96 |
| 0 / 11 | 50 % | −10,44 | −73,88 |

Bei halber Menge liegt ein Teil des Kapitals still. Ein kleinerer Verlust ist daher kein Nachweis besserer Ausführung. 0 / 11 überträgt den Tarif von Revolut X auf Binance-Kerzen mit 2 bp zusätzlicher Taker-Reibung. 8 / 12 verwendet das günstigere OKX-EWR-Szenario auf derselben Preisreihe. Die Taker-Alternative 37 bp je Seite kostet bei 30 Minuten −711,28 bzw. −772,23 USDT netto. Das sind keine historischen Orderbücher dieser Anbieter.

## RE54 · Wirtschaftliche Grenze

[Break-even-Tabelle](edge.csv). Die symmetrische Schwelle für den gesamten Korb wird über die Endwerte mit Wiederanlage berechnet. Bei 30 Minuten sind es 3,706 und 2,080 bp je Seite. Ein einzelner Trade mit Kostenanteil f pro Seite muss um mehr als 2f/(1−f) steigen. Bei 7 bp entspricht das 0,1401 %, bei 12 bp 0,2403 %, bei 37 bp 0,7427 %. Die Gebührenannahmen gelten für beide nominalen Handelswerte. Spreads werden nicht ein zweites Mal belastet. Auf dem Spotkonto weder Short noch Funding.

## RE55 · Vergleich mit anderen Märkten

Die unveränderte 3-%-Schwelle liefert bei SPY und QQQ im früheren Fenster keine Trades und danach nur drei bzw. sieben. Bei Gold und EUR/USD sind es null. Deshalb ist ein direkter Renditevergleich kaum aussagekräftig. Für die vorab festgelegte zweite Regel muss die Spanne größer als das Doppelte des Medians der 100 vorherigen gültigen Stundenfenster sein. Die Fenster überlappen sich, der Median verwendet keine zukünftigen Preise. Der Test bleibt explorativ. Je Anlage ein eigenes Konto mit 1.000 USD und rechnerischen Bruchteilen ohne Hebel, 15 Minuten Wartezeit, 30 Minuten Haltedauer, 75 Minuten Sperre.

| Markt und Zeitraum | Trades | Netto 1 bp je Seite | Netto 3 bp je Seite | Ohne beste 5 Trades bei 1 bp |
|---|---:|---:|---:|---:|
| SPY 2015–19 | 514 | −87,92 | −257,42 | −114,15 |
| SPY 2020–04/2024 | 443 | +61,53 | −110,85 | −28,55 |
| QQQ 2015–19 | 575 | −125,84 | −305,45 | −155,96 |
| QQQ 2020–10/2024 | 509 | +63,50 | −132,41 | −44,20 |
| Gold 11/2020–09/2023 | 1.532 | −248,01 | −592,55 | −293,84 |
| EUR/USD 01/2021–09/2023 | 1.675 | −288,57 | −635,96 | −317,26 |

[Einzelergebnisse](transfer.csv) und [Kostenschwellen](external_edge.csv). Die spätere Kostenschwelle je Seite liegt bei 1,67 bp für SPY und 1,60 bp für QQQ. Hypothetische Hürden ohne Wechsel-, Halte- oder Rollkosten. Unterschiedliche Zeiträume, Instrumente und Quellen. Die US-ETFs sind Kursproxies, kein Ausführungsnachweis für EUR-UCITS-ETFs oder CFDs. Bei Gold und Devisen fehlt die frühe Periode. Keine verlässliche Kontrolle der Broker-Rolloverzeit. Keine Aussage über andere Meridian-Strategien.

### Daten und Prüfungen

- [354 Monatsarchive](manifest.csv) von [Binance](https://github.com/binance/binance-public-data), geprüft gegen SHA-256. Je Coin 16 fehlende 5-Minuten-Slots, keine Auffüllung. Unvollständige Raster werden für alle Haltedauern gemeinsam ausgelassen. Alle 3.135 Zeitpunkte und Einstiegs-Opens separat mit der 15-Minuten-Reihe abgeglichen.
- [SPY](https://github.com/BrianWeiss1/StockList), [QQQ](https://github.com/lvrusu/QQQ_price_data), [Gold und EUR/USD](https://github.com/TheSnowGuru/nasdaq-sp500-Futures-Financial-Time-series-Tick-Bar-Data) sind öffentliche Drittarchive. Eingangsdateien in transfer.py mit Prüfsummen fixiert. Für US-Daten lokale Kerzenstarts New York angenommen. Nur vollständige Tage 09:30–15:55, ohne 3. Juli, Freitag nach Thanksgiving und 24. Dezember. SPY enthält 11.289 identische Duplikate, vor Auswertung entfernt. Die Daten sind nicht gegen einen zweiten Feed oder sämtliche offiziellen Handelskalender geprüft. Keine Handelssignale über Lücken. FX und Gold in Zeit des Quellarchivs.
- [378 Berechnungen](scores.csv), davon 54 Körbe. Drawdown aus 5-Minuten-Bewertungen, bei Maker-Eintritt ab Schluss der angenommenen Ausführungskerze, kein Intrabar-Drawdown. no5 und no5weeks ziehen positive Spitzenbeiträge aus denselben Trades bzw. ISO-Verkaufswochen ab. [Prüftabelle](screen.csv) ohne automatische Aktivierung. Die Kostenhürden und fehlenden Ausführungsbelege schließen alle Kandidaten aus.
- [Claude #2800](https://github.com/Achi1984/meridian/issues/2800), [Lauf](https://github.com/Achi1984/meridian/actions/runs/52069328724), Artefakt 17959294133. Gegenrechnung für jeden Taker-Abschluss und die Einzelschwelle. Zwei falsche Sollwerte im gelieferten Test korrigiert. 1.000 bei Kauf 100, Verkauf 110 und 10 bp ergeben +97,8022. Bei konstantem Kurs und 7 bp sind es −1,3990. Referenzformel unverändert. Copilot-Zuweisung #2801 von GitHub mit 403 abgelehnt. Maker-Grenzen, Teilmengen und Kontrollsummen lokal getestet.

### Reproduktion

Python 3.12, pandas 2.2, NumPy, curl. Im Verzeichnis research/re5155 mit verfügbaren historischen Quellen ausführen. Die Skripte laden nur die benannten historischen Archive. Lokale Rohdaten gehören nicht in den Commit.

```sh
python acquire.py
python study.py
python reconcile.py
python transfer.py
python check.py
python -m unittest -q
```

Der Orderbuchvergleich ist eine separate Momentaufnahme. [Nachrechnung](crypto.md) auf Basis der publizierten gewichteten Summen. Keine Zugangsdaten erforderlich.
