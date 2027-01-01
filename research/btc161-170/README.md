# BTC161–170 · Lohnt sich der Nachkauf?

Vorabregeln #3643 auf #3636. Historische Diagnose auf bereits verwendeten Daten (Binance USD-M ALGOUSDT, Januar bis November 2026). Keine Umstellung. Bei positivem BTC-Regime fehlen 14 von 62 Maker-Ausführungen. In zwölf Fällen steigt der Preis bis zum ersten Schluss bereits über 7 bp, einmal bleibt er gleich. Ein Anstieg von 2,29 bp scheitert an zu geringem Volumen. Kein einziger adaptiver Nachkauf, auch nicht unter den übrigen 97 Signalen. Das Verhalten bei ausgelöstem Wechsel ist historisch ungeprüft.

| BTC aufwärts, 120 Minuten | Anzahl | Netto | Doppelte Kosten | Ohne September, normal |
|---|---:|---:|---:|---:|
| Direkt |62|176,71|89,72|−31,90|
| Maker |48|255,35|211,94|26,22|
| Immer nachkaufen |62|177,07|114,11|−35,46|
| Adaptiv |48|255,35|211,94|26,22|

USDT summiert bei je 1.000 Nominal ohne Wiederanlage. Die 14 Nachkäufe im Kontrolllauf liegen am Ausführungszeitpunkt 8,41 bis 53,29 bp über der Referenz, im Mittel 25,33. Drei Gewinner, elf Verlierer und netto −78,27. Auf denselben Terminen wäre ein Direkteinstieg netto −42,96 gewesen. Ohne September und bei doppelten Kosten bleibt Maker bei −3,52. Keine unabhängige Bestätigung. Keine Anpassung der Schwelle.

## Verfahren

- BTC161–163 übernehmen Termine und BTC-Zustand aus BTC20 über BTC160, einschließlich 97 Kontrollterminen im fallenden BTC-Regime. t ist eine Minute nach geplantem Zeitpunkt. Striktes Durchhandeln des auf 0,00001 abgerundeten Kauflimits 2 bp unter dem Open in Minute t.
- BTC164–166 vergleichen direkten Kauf, Verfall, bedingungslosen und adaptiven Nachkauf. Die Entscheidung nach der ersten Minute verlangt einen Anstieg bis einschließlich 7 bp sowie positives Basisvolumen mindestens auf dem Median der 60 vorherigen Minuten. Kauf erst zum Open t+2. Der Entscheidungswert ist keine Ausführungsgarantie. Aktiver Verkauf t+120. t+240 nur Sensitivität auf gleichem Kalender, mit möglichen Überschneidungen.
- BTC167–168 rechnen 7 bp aktiv und 2 bp passiv je Seite bzw. das Doppelte plus QT161-Funding für die tatsächliche Modellhaltedauer. Kein exakter Spread, keine Warteschlange, Latenz, Teilausführungen oder garantierten Fills. misses.csv zeigt die ausgelassenen Termine mit hypothetischem Nachkauf und Direkteinstieg. summary.csv enthält alle Szenarien. extra ist der PnL der Nachkäufe.
- BTC169–170 Gegenprüfung der Entscheidungsgrenzen (#3647) und vollständiger Abgleich der beiden 120-Minuten-Kontrollen mit dem BTC160-Ledger. Die Portfolioauswertung in #3644 verwendet nur die BTC-Aufwärtsphase.

## Reproduktion

Von der Branchwurzel aus in einer separaten Arbeitskopie mit Python 3.11+, pandas, numpy, curl, Git und tar. Die Binance-Archive werden beim ersten Mal nach QT161-Prüfsummen bezogen.

```sh
git fetch origin pull/3630/head
tmp=$(mktemp -d)
git archive b57acb45ce2789d566a077ac46e0e58a3a105838 research/qt161-180 | tar -x -C "$tmp"
cp -R research/btc161-170 research/btc151-160 research/btc11-20 research/btc-lead "$tmp/research/"
cd "$tmp/research/btc161-170"
python adaptive.py
python -m unittest
```

events.csv entsteht lokal für QT441. Mit catch_ref.py im Python-Pfad optional `python -c 'from adaptive import run; from catch_ref import catchup; run(catchup)'`.
