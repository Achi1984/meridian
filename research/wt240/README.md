# WT211–240 · SOL-Kaskaden auf zusätzlichen Dezemberdaten

**Entscheidung**  
Keine Aktivierung. Im vorab festgelegten Zusatzzeitraum sank das Modellkapital bei einfachen Kosten von 150 auf 140,20 USDT. Elf Trades auf drei Einstiegstagen erlauben keine verlässliche Schätzung der langfristigen Rendite. Regeln unverändert lassen. Keine zusätzliche Woche nach Ergebnis auswählen.

[Vorabplan](PLAN.md) · [Stundenabdeckung](hours.csv) · [Handelsfolge](trades.csv) · [Ergebnisse](results.json) · [Quellprüfsummen](archives.json) · [Empfangstest](live.json)

## WT211–218 · Zweite Quelle

[CryptoHFTData](https://www.cryptohftdata.com/exchanges/binance) archiviert den öffentlichen Binance-Futures-Stream stundenweise. Der kostenlose Abruf erfolgte ohne Schlüssel und mit weniger als 60 Dateien pro Minute. Für den 1. bis 8. Dezember 2026 UTC lagen alle 192 SOLUSDT-Dateien vor. Der 1. Dezember war bereits in WT180 enthalten und dient ausschließlich als Kontrolltag. Nur die folgenden 168 Stunden zählen zum Zusatztest. Sieben neue Kalendertage schließen die mehrjährige Lücke aus WT210 nicht. Auch ein zweiter Anbieter kann im öffentlichen Stream ausgelassene Ereignisse nicht rekonstruieren.

Für den Quellenvergleich zählt die Handelszeit der Zwangsorder. Der Empfangszeitpunkt muss im gleichen UTC-Viertelstundenbalken liegen. Das entspricht dem [Tardis-Mapper](https://github.com/tardis-dev/tardis-node/blob/master/src/mappers/binance.ts). Von 398 Beobachtungen des Kontrolltags erfüllen 396 die Zeitbedingung. Die Häufigkeiten nach Unixsekunde und Kauf- oder Verkaufsseite stimmen für alle 396 mit Tardis überein. Das prüft keine eindeutigen Order-IDs. Die gleichen 24 Kaskaden, neun Primärsignale und zwei abgeschlossenen Positionen ergeben 146,72 USDT wie in WT180. Beide Archive beruhen auf derselben Börse.

## WT219–230 · Eigener Datensammler

[collector.py](collector.py) öffnet nur den öffentlichen Binance-Marktstream für SOLUSDT. Er speichert forceOrder-Rohmeldungen mit Handelszeit, lokaler Empfangszeit, Richtung, Durchschnittspreis und ausgeführter Menge in SQLite. Der Markpreisstrom dient als Verbindungskontrolle. Eine Dateisperre verhindert mehrere Schreiber auf demselben Pfad. SQLite WAL und einzelne Transaktionen erhalten bestätigte Daten nach Neustart. Wiederholungen mit identischer Handelszeit, Seite, Preis und Menge werden im Protokoll festgehalten. Der Schlüssel ist ein Ersatz für die fehlende Order-ID. Für die Regel zählt jede Sekunde je Seite ohnehin nur einmal.

Die Auswertung akzeptiert Zeitabschnitte zwischen zwei fortlaufenden Markpreis-Meldungen derselben Verbindung, wenn beide Uhren um höchstens drei Sekunden voranschreiten. Nach Verbindungsabbrüchen gilt die Zwischenzeit als unbekannt. Die Schwellen betreffen die Aufzeichnungsqualität. Sie ändern die Handelsregeln nicht. Eine intakte Verbindung garantiert keine vollständige Auslieferung des Liquidationskanals.

Der einmalige Lesetest am 01.01.2027 lief 75 Sekunden und erhielt 75 Markpreis-Meldungen über eine Verbindung ohne protokollierte Fehler. Keine SOL-Zwangsorder und kein vollständiger Viertelstundenbalken. Den tatsächlichen Empfang einer Liquidation im eigenen Livebetrieb muss ein längerer Test noch bestätigen. Kein Hintergrunddienst wurde aktiviert.

## WT231–236 · Neue historische Woche

| 2.–8. Dezember 2026 UTC | Anzahl |
|---|---:|
| Meldungen | 8.475 |
| Im gleichen Balken empfangen | 8.472 |
| Kaskaden nach WT180 | 322 |
| Sinkendes Open Interest und nachlassender Druck | 95 |
| Zusätzlich positiver BTC-Verlauf über 24 Stunden | 31 |
| Neue Positionen nach Belegungsprüfung | 11 |
| Gewinnziel / Stop | 2 / 9 |

Die letzte Position vom Kontrolltag belegte die Ausstiegskerze am 2. Dezember um 23 Uhr UTC. Die neue Woche wurde mit freiem Konto sowie mit diesem belegten Intervall geprüft. In beiden Fällen erfolgte der erste Einstieg am 6. Dezember. Die elf neuen Positionen sind identisch. Der vorherige Verlust ist in keinem der beiden Zusatztests enthalten.

| Modellkosten pro Seite | Endwert aus 150 USDT | Rendite |
|---|---:|---:|
| 7 bp | 140,20 | −6,54 % |
| 14 bp | 138,75 | −7,50 % |
| 21 bp | 137,33 | −8,45 % |

Größter Rückgang zwischen Abschlüssen 7,98 %, längste Verlustserie fünf. Historische Finanzierung jeweils separat. Die angezeigten Modellpreise sind keine eigenen Ausführungen. Die historische Woche ist für diese WT-Regel zusätzlich ausgewertet und kein prospektiver Test. Das Verfahren verwendet die [WT180-Regel](../wt180/README.md) mit primärer Kaskadenrichtung, positivem BTC-Verlauf auch für Shorts, nominal zwei Dritteln des jeweiligen Kontos, Stop 1,5 % und Ziel 2,5 %. Bei konkurrierenden Treffern gilt der Stop zuerst. Keine Optimierung und keine Änderung bestehender Konten oder Apps.

## WT237–240 · Gegenrechnung

[Claude #3851](https://github.com/Achi1984/meridian/blob/bb30a6eafdfb941e7111b1811e4a92ae08931d31/research/wt240-claude/coverage_ref.py) bestätigt die Intervallabdeckung im Kurztest und in 3.375 Grenzfällen. [Copilot #3854](https://github.com/Achi1984/meridian/blob/12687a3ea28a522693541ce507bc9087b976866a/research/wt240-copilot/clock_ref.py) bestätigt die Zeitzuordnung für 8.873 Meldungen und 14.400 synthetische Fälle. Alle zehn lokalen Tests bestanden. Beim zweiten Abruf wurden zusätzlich Orderstatus, Durchschnittspreis und ausgeführte Menge geprüft. Alle 192 Parquet-Prüfsummen und die daraus abgeleiteten Zeit- und Richtungsdaten waren identisch. SHA-256 der lokalen hours.json lautet b25c86b26899b4e6692b501b89b1504d2835668ce03e318fba7c2e6d0a64b84d. Diese Kontrollen prüfen einzelne Funktionen. Sie beweisen weder die Vollständigkeit des Feeds noch einen Handelsvorteil.

[Erstabruf](https://github.com/Achi1984/meridian/actions/runs/53203629539) · [Binance, Tardis und Kurztest](https://github.com/Achi1984/meridian/actions/runs/53203801987) · [Zweiter Abruf mit Ausführungsprüfung](https://github.com/Achi1984/meridian/actions/runs/53204136820) · [Anleitung](METHOD.md)
