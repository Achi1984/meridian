# M15.06–10 · Binance-Signal am OKX-Orderbuch

**Entscheidung M15.10 — kein zusätzlicher Vorwärtstest.** Im Hauptvergleich bleiben nach dem modellierten Einstieg am OKX-Orderbuch +153,57 USDT. Das Jahr 2025 steuert +441,26 bei. Ohne 2025 verbleiben −287,69. Der zusätzliche Belastungstest scheitert. Keine Änderung an bestehenden Tests, Konten oder Strategien. 2027 ist gesperrt.

[Vorabplan #2468](https://github.com/Achi1984/meridian/issues/2468) · [Claude #2469](https://github.com/Achi1984/meridian/issues/2469) · [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51664328906) · [Vergleiche](summary.csv) · [210 Kontoläufe einschließlich überlappender Teilgruppen](results.csv)

## M15.06 · Was war am Signalzeitpunkt verfügbar?

Der [Kalender](calendar.csv) enthält die 549 vollständigen Binance-Ereignisse aus M14.100. Nur 236 gehören zum [bisherigen gemeinsamen Universum](../m1505/jobs.csv). 313 bleiben ungeklärt, darunter ältere und ausgeschlossene Symbole. Ihr Fehlen belegt keine fehlende Handelbarkeit. Binance-Start ist der erste archivierte Handelstag, OKX-Start der zuvor abgeglichene Archivtag. Die früheste dieser beiden Beobachtungen ist kein weltweites Erstlisting. Tokenmigrationen und Symboländerungen können die Zuordnung verfälschen.

| Verfügbarkeit am Binance-Signal | Bestätigtes OKX-Startdatum | Gesamte Vergleichsgruppe inkl. bestätigter Fälle |
|---|---:|---:|
| Gemeinsame Symbole |80|236|
| OKX erst nach Signal |21|55|
| OKX schon vor Signal gestartet |59|181|
| Kurs und Funding auswertbar |59|178|
| Zusätzlich Buch und Kontraktfaktor |55|165|
| Tatsächlich im Buchmodell gebucht |55|164|

Kein Start am Signaltag selbst. 55 spätere Listings werden übersprungen. Für MEMEFI, PUFFER und ZKJ fehlen vollständige Verläufe. 9 weitere ohne verwertbaren Snapshot, 4 ohne sicheren Faktor. Ein Platzkonflikt im breiten Buchmodell. Alle 236 Datumsberechnungen gegen Claude geprüft. Die 80 bestätigten Starts entstammen einer früheren Vorauswahl nach BTC-Phase an Tag 7. Ergebnisse sind explorativ.

## M15.07 · Vergleich derselben Signale

Kontostart 5.000 USDT, vier Plätze, 250 USDT fixes Nominal, regulär fünf Tage und 10 % Nettostopp aus [M14.95](../m1495/README.md). Binance-D30 um 00 Uhr UTC, Priorität nach vorab bekanntem Binance-Umsatz. 7 Basispunkte je Seite inklusive modellierter Slippage. Die Buchvariante behält diese Kosten zusätzlich zum Abschlag für den Einstieg bei. Stress+ schließt Einstiege 2025 aus, verwendet 14 Basispunkte je Seite und zusätzlich 50 Basispunkte auf Stoppkäufe. Anschließend entfallen rechnerisch die fünf besten verbleibenden positiven Einstiegswochen ohne Nachbelegung.

| Hauptgruppe | Trades | Netto USDT | Rückgang vom Höchststand | Ohne 2025 | Stress+ |
|---|---:|---:|---:|---:|---:|
| [Binance](confirmed_binance.csv) |59|244,91|6,95 %|−187,77|−364,98|
| [OKX Open](confirmed_open.csv) |59|273,40|6,88 %|−168,50|−343,54|
| [OKX Open bei belegtem Buch](confirmed_paired.csv) |55|154,59|7,03 %|−287,32|−372,60|
| [OKX Buch](confirmed_book.csv) |55|153,57|7,03 %|−287,69|−372,89|

Die vier nicht belegten Einstiege APT, STX, BLUR und SUI tragen im Open-Modell zusammen +118,82 USDT bei. Der Unterschied durch die geänderte Stichprobe überwiegt den Kursunterschied von rund −1,02 USDT auf den 55 Paaren. In der [breiten Buchvariante](all_book.csv) bleiben +453,40, ohne 2025 −66,12 und im Stress+ −640,02. Keine dieser Modellrechnungen belegt eine tatsächliche Ausführung.

[Einzelbelege](events.csv) mit Altersabstand, Preisen, Mengen und Ablehnungsgrund. Der erste archivierte OKX-Snapshot bis 60 Sekunden nach Mitternacht wird über höchstens 50 Gebotsstufen bis 250 USDT Erlös ausgewertet. Kontraktfaktor aus der vorigen Stunde. Medianer Zeitversatz 7 ms, Maximum 59.999 ms bei ETHFI. Keine historischen Lotgrößen, Warteschlangen, Latenzgarantien oder Ausstiegsbücher. Das gesamte Hoch der ersten Stunde kann auch einen Ausschlag vor dem modellierten Einstieg enthalten. Eröffnungsbewertung zum Buchpreis, Funding wie M15.01 mit Minutenschluss als Markpreisnäherung und verspäteten Buchungen zur Folgestunde. Bereits vor dem Snapshot abgerechnetes Funding wird ausgeschlossen. Ein Trade mit fehlenden Folgedaten ist rückblickend ausgeschlossen. Das kann die Stichprobe verzerren.

## M15.08 · Welcher Starttag?

Auf denselben 59 bestätigten, zum Binance-Termin bereits gelisteten Kontrakten erzielt der [eigene OKX-Tag 30](confirmed_own.csv) −6,16 USDT, der [frühere der beiden Starts plus 30 Tage](confirmed_first.csv) +106,56 und der [Binance-Termin auf OKX](confirmed_signal.csv) +273,40. Alle drei Varianten verwenden hier den modellierten Eröffnungskurs. Die 21 späteren Starts fehlen in allen drei Varianten, daher weicht der OKX-Wert von M15.01 ab. Die gemeinsame Stichprobe war beim früheren Einstieg teilweise noch unbekannt. Die Auswertung dient nur der Zuordnung.

| Reihenfolge in der breiten Gruppe | Buch-Trades | Netto | Ohne 2025 | Stress+ |
|---|---:|---:|---:|---:|
| Beide am selben UTC-Tag |65|356,47|104,78|−250,18|
| OKX zuerst |40|89,25|−41,20|−314,72|
| Binance zuerst, OKX vor Signal |60|−8,47|−129,70|−319,24|

Getrennte Konten haben eigene freie Plätze. Die Zeilen lassen sich nicht zum Gesamtportfolio addieren. Die Reihenfolge am selben Tag ist unbekannt. Ein beobachteter Vorteil dieser Gruppe ist kein validierter Filter.

## M15.09 · Angebotsereignisse

[Vorab verfügbare Quellen und zeitliche Zuordnung für SUI, BABY und APT](unlocks.md). Für SUI und APT fehlt ein verwertbarer Snapshot zum Binance-Termin. BABY erreichte den Nettostopp. Die Beispiele erlauben keine Kausalaussage. Es wurde kein Filter nachträglich eingebaut.

## Reproduktion

Python 3.11+, pandas und numpy, im Ordner scripts/m1510. Die ersten zwei Befehle verwenden nur gespeicherte Dateien. Für das Replay gelten die Eingaben aus M15.01. OK ist das bisherige OKX-Archiv. Für NEW fetch10.py mit Index 0 bis 7 in einem getrennten Verzeichnis mit Kopie von jobs.csv ausführen und ok0.jsonl bis ok7.jsonl gegen archive.sha256 prüfen. Die identischen Dateinamen der beiden Archivserien erfordern separate Verzeichnisse.

    python calendar15.py
    python -m unittest discover
    python run10.py EXTRA LATE HOUR OK NEW

Die Felder age und ok_age messen Kalendertage am jeweiligen Handelsplatz. paired und book teilen die Buchstichprobe. own, first und signal verwenden die Schnittmenge der auswertbaren beiden Kalendertermine. Gruppen und Modelle sind keine unabhängigen Versuche.
