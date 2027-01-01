# QT601–620 · Wann schadet der Ausstieg?

Vorab #3749 auf #3737. ALGO 120 unverändert beobachten. Fehlausbrüche pauschal auszulassen kostet zu viele Gewinner. Der Vorteil des früheren Verkaufs hängt bei ALGO und DOT am selben Termin. Kein weiterer Markt ist belastbar bestätigt.

## QT601–605 · Gleiche Ausführung

Kalender #3753, nur BTC20 positiv und Tageseröffnung oberhalb SMA200. Long, Januar bis November je Jahr, UTC. Alle 1.596 historischen Kostenzeilen für ALGO, DOT und XRP vor der SMA-Auswahl stimmen mit QT560 bzw. QT540 überein. Für ADA und XLM zusätzlich 72 über Prüfsummen gesicherte Tagesarchive mit aggregierten Abschlüssen. Preisraster in USDT für ALGO und XLM 0,00001, DOT 0,001, ADA und XRP 0,0001. Keine Rekonstruktion historischer Rasterwechsel.

Direkt ab fünffachem Signalvolumen gegenüber dem Median der vorherigen 96 Viertelstunden. Sonst Kauflimit 2 Basispunkte unter der Minutenöffnung abgerundet. Anteil aggressiver Verkäufe strikt darunter von Sekunde 1 bis vor Sekunde 60, geteilt durch 1.000 USDT, maximal 100 %. Sieben Basispunkte aktiv, zwei passiv je Seite. Stress verdoppelt diese Kosten. Funding separat. Teilfüllungen sind Schätzungen ohne tatsächliche Warteschlange.

## QT606–610 · Vergleich in USDT bei 1.000 Nominal je Einstieg

| Markt | Ausführungen Basis | Basis 120 min | Fehlausbruch auslassen | ATR-Ausstieg | ATR doppelte Kosten |
|---|---:|---:|---:|---:|---:|
|ALGO 2022–26|255|462,72|165,48|495,21|242,89|
|DOT 2022–26|178|−198,69|98,79|−153,78|−337,13|
|ADA 2026|24|4,05|25,82|4,90|−18,82|
|XLM 2026|18|−15,56|3,98|−40,71|−59,40|
|XRP 2026|13|−4,11|−55,70|16,39|4,07|

In der gleichen Periode 2026 erreicht ALGO mit ATR +263,81, DOT +91,23. Bei ADA, XLM und XRP ist jede Variante ohne ihre drei größten positiven Einzelbeiträge negativ. Bereits untersuchte Märkte und wenige Füllungen. Keine unabhängige Bestätigung.

QT611–614. Die 116 ausgeführten ALGO-Fehlausbrüche bringen +297,25. Darunter der Gewinn vom 22.11.2024 mit +110,29. Bei DOT wirkt derselbe Filter über die gesamte Zeit entgegengesetzt, verschlechtert aber 2026 das Ergebnis um 60,47. Kein marktübergreifender Ausschluss. Der ATR-Ausstieg verändert bei ALGO 41 Verkaufszeitpunkte. 18 besser, 21 schlechter und 2 unverändert. Alle drei größten ALGO-Gewinner bleiben bis Minute 120.

## QT615–620 · Portfolio und Konzentration

ALGO/DOT zu gleichen Teilen, Startkapital 1.000 USDT, durchlaufend. Ein Viertel der Kelly-Quote ab 30 strikt abgeschlossenen gefüllten Gruppen, gedämpft mit n/(n+30). Reservierung wie QT580 auch nach frühem Ausstieg, kein Vorziehen der nächsten Position. Bei ausgelassenen Signalen wird keine Position reserviert. Keine Wiederbelegung aus dem ausgefilterten Kalender. Rückgänge nur an Gruppenenden.

| Variante | ALGO Kelly | Mix Kelly | Mix Rückgang | Mix fix 25 % |
|---|---:|---:|---:|---:|
|Basis|35,84|9,53|0,74 %|28,71|
|Fehlausbrüche auslassen|10,92|13,50|0,37 %|30,07|
|ATR|37,70|22,37|0,92 %|39,48|

Unter doppelten Kosten bleibt der Mix in allen drei Kelly-Rechnungen inaktiv. Die größte ATR-Verbesserung entsteht bei beiden Märkten am 03.02.2025 um 00:16 UTC. Gegenüber 120 Minuten werden bei ALGO 100,39 und bei DOT 110,37 USDT Verlust vermieden. Ohne diesen Termin verschlechtert ATR die Nominalrechnung um 67,91 bzw. 65,46. Mit vollständig neu berechneten Gewichten ohne beide Signale erreicht das Kelly-Portfolio +46,00 in der Basis und +35,30 mit ATR. Diese Auslassung ist eine nachträgliche Diagnose.

ledger.csv enthält beide Kostenstufen. years.csv vergleicht base mit skip und stop jeweils getrennt. year 0 ist die Gesamtsumme, ex3 entfernt die größten drei positiven Einzelbeiträge. effects.csv zeigt die größte Verbesserung und die übrige Wirkung. risk.csv enthält die Konten, omit.csv die Diagnose ohne das gemeinsame Ereignis. fixed ist wie QT600 eine nachträglich auf die quadratischen Gewichte abgestimmte Kontrolle. quarter ist die feste 25-%-Quote. Vier lokale Tests und fünf bytegleich reproduzierte CSV-Dateien. Claude #3750 und Copilot #3752 prüfen die Signale in #3753.

Python 3.11+, pandas, numpy, Git, tar und curl. Erster Lauf lädt öffentliche Archive. Ab Branchwurzel ausführen.

```sh
git fetch origin pull/3753/head
tmp=$(mktemp -d)
git archive c458204f7e09ac1af238ac30fd108b5242d83900 research/btc171-180 research/btc191-200 research/btc241-250 | tar -x -C "$tmp"
cp -R research/qt601-620 research/qt581-600 research/qt561-580 research/qt541-560 research/qt521-540 research/qt481-500 research/qt441-460 "$tmp/research/"
cd "$tmp/research/qt601-620"
python compare620.py
python diagnose.py
python -m unittest
```
