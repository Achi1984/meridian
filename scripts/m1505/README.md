# M15.01–05 · Tag 30 an zwei Börsen

**M15.05 · Kein neuer Paperbot.** Die OKX-Replikation mit belegtem Listingtag verliert 180,84 USDT. Vergleichbare Preisbewegungen am selben Kalendertag bestätigen die Wahl des 30. Tages nicht unabhängig. Kein Konto, Bot oder Zeitplan wurde verändert. 2027 ist gesperrt.

[Vorabplan #2465](https://github.com/Achi1984/meridian/issues/2465) · [Claude #2466](https://github.com/Achi1984/meridian/issues/2466) · [60 Kontoläufe](results.csv) · [Alle Termine](pairs.csv) · [Quellen je Starttag](jobs.csv)

## M15.01 · Kontovergleich

Short zu 250 USDT am Open um 00 Uhr UTC, 30 Kalendertage nach dem jeweiligen Kontraktstart. 5.000 USDT, vier Plätze, Volumenpriorität D−6 bis D−2, 10 % Nettostopp, längstens 120 Stunden. [Modell M14.95](../m1495/README.md). Jeweils 7 bzw. 14 Basispunkte je Seite inklusive modellierter Slippage. Stress+ schließt Einstiege 2025 aus, verwendet 14 Basispunkte und 50 zusätzliche Basispunkte bei Stopps und zieht danach die fünf besten verbleibenden positiven Einstiegswochen ohne Neubelegung ab. Netto in USDT. DD auf Stundenbasis.

| Stichprobe | Trades | Netto | DD % | 2× Kosten | Stress+ |
|---|---:|---:|---:|---:|---:|
| [OKX bestätigt](confirmedOKX.csv) |80|−180,84|8,57|−195,23|−579,89|
| [Binance dazu](confirmedBinance.csv) |80|214,18|7,63|200,70|−510,03|
| [OKX breit](broadOKX.csv) |228|292,38|10,79|248,05|−786,65|
| [Binance breit](broadBinance.csv) |229|866,45|9,12|827,40|−630,19|
| [OKX gleicher Tag breit](sameOKX.csv) |72|378,11|4,86|364,18|−226,82|
| [Binance gleicher Tag breit](sameBinance.csv) |72|372,03|4,86|358,52|−233,64|

Das frühere Tag-7-Universum aus #2378 enthält gemeinsame Ticker. Die offizielle Validierung konzentrierte sich damals auf neutrale BTC-Phasen an D7. Das selektiert die Primärgruppe. 236 Kandidaten erfüllen den Abgleich mit M14.100, davon 80 mit zusätzlicher OKX-Quelle. Archivlücken bei ORDI und PONS, Fundinglücken bei BICO und PEOPLE. 232 vollständige Paare, wegen unterschiedlicher Platzbelegung weniger Trades. Keine zufällige oder zeitlich unabhängige Stichprobe. Keine Gleichsetzung mit den 500 ursprünglichen Binance-Trades.

## M15.02 · Welches Datum wird gehandelt?

OKX-Start aus erster erfasster Transaktion im Startmonat und Katalogtag, bei 80 zusätzlich nach früherer Prüfung der Börsenmeldung. Jahreskorrekturen bei GAL, MOVR, NMR, JOE und LQTY wie in #2378. Binance-Start ist der erste verfügbare Tagesbalken. Tickeridentität kann Migrationen und Einheitenwechsel übersehen. Das Tokenalter bleibt unbekannt.

Von 80 bestätigten Terminen fallen 19 auf denselben Tag. OKX +123,09 und Binance +123,26, medianer absoluter Unterschied der Opens 5,24 Basispunkte. Bei den übrigen 61 Terminen stehen −303,93 auf OKX und +90,92 auf Binance. Das ist eine Zerlegung nach Kalenderdatum, kein kausaler Börseneffekt. Der Median der absoluten Preisabweichung bei allen 72 zeitgleichen Paaren beträgt 5,91 Basispunkte. An unterschiedlichen Tagen ist ein Vergleich der Opens kein Spread.

## M15.03 · 250 USDT im historischen Orderbuch

[Orderbuchprüfung](depth.csv) am ersten archivierten Snapshot ab Mitternacht bis 60 Sekunden danach. Für 76 von 80 Terminen reichen bis zu sieben der ersten 50 Geldkursstufen für 250 USDT geteilt durch den besten Geldkurs. Medianer Zeitversatz 6 ms, Median-Spread 3,16 Basispunkte, durchschnittlicher zusätzlicher Abschlag gegenüber dem besten Geldkurs 0,58 Basispunkte. Vier Fälle ohne vollständigen Nachweis. Kontraktfaktor aus dem Verhältnis von Basisvolumen und Kontraktzahl vor Einstieg. Der Walk wurde unabhängig mit Claude gegengeprüft. Keine historischen Lotgrößen, tatsächlichen Fills, Garantien für Stoppliquidität oder Latenzsimulation. Keine spätere Buchinformation steuert die Auswahl.

## M15.04 · Angebot

[Prüfung der Veröffentlichungstermine](unlocks.md). Bei SUI fällt eine angekündigte Freigabe nur in eines der beiden Haltefenster. Drei Beispiele ersetzen kein vollständiges Ereignisregister. Keine Kausalaussage und kein neuer Filter.

## Datenqualität und Reproduktion

Dezember 2021 bis November 2026 UTC. Binance wie #2464. OKX-Minuten zu Stunden aggregiert. Fundingraten mit vorherigem Minutenschluss als Näherung für den fehlenden Markpreis. Exakte Stundenereignisse nach Einstieg bis einschließlich Ausstieg. Bei verzögerten Zeitstempeln erst am nächsten Stundenwechsel erfasst, dadurch mögliche Abweichung bei Stopps in derselben Stunde. Nachträglicher Ausschluss aller verzögerten und unsicheren Volumenfälle ergibt für 73 bestätigte OKX-Fälle −292,59 USDT. Historische Markpreise, reale Gebühren und Intrastunden-Drawdowns bleiben offen.

15 vollständige Altfälle ohne verlässlichen USDT-Umsatz. Wenn möglich Basisvolumen mal Schlusskurs, sonst null als Sortierwert. [Kontrollläufe](priority.csv) mit diesen Fällen jeweils ganz vorn und ganz hinten ändern keine Auswahl. Die Prüfsummen in archive.sha256 beziehen sich auf die zusammengeführten Daten des [Archivlaufs](https://github.com/Achi1984/meridian/actions/runs/51663304470) und der [Nachprüfung](https://github.com/Achi1984/meridian/actions/runs/51663703368).

Im Ordner mit Python 3.11+, pandas und numpy. jobs.csv ist eingefroren. select15.py kann es mit dem Pfad zu ok60 aus #2378 neu aufbauen. Für das korrigierte Archiv fetch15.py mit Argument 0 bis 7 ausführen. merge15.py dient nur der Zusammenführung des ursprünglichen und des ergänzenden Laufs. EXTRA, LATE und HOUR wie M14.95. OK bezeichnet den Ordner mit ok0.jsonl bis ok7.jsonl.

    python run15.py EXTRA LATE HOUR OK
    python -m unittest discover

Die Unit-Tests können die gespeicherten Ergebnislisten auch ohne Roharchive prüfen. Die Konten strict und confirmed_same sind ergänzende Diagnosen. Keine neue Modellwahl anhand dieser Teilgruppen.
