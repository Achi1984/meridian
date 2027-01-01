# QT461–480 · Volumenbelege und gemeinsames Kelly-Budget

Vorab #3656. Kein Einsatz. Das Ergebnis hängt von wenigen Tagen und der Modellierung von Teilausführungen ab. Januar bis November 2026, bereits ausgewertete Binance USD-M Daten.

## ALGO 120 im positiven BTC-Regime

QT461–465 prüfen 45 öffentliche Tagesarchive mit aggregierten Abschlüssen und Prüfsummen. Für alle 62 Termine liegen Daten vor. Alle 45 HEAD-Anfragen für bookTicker lieferten HTTP 404. Exakter Spread, Gebote und Warteschlangenposition bleiben unbekannt. QT166 liefert bei 56 Einstiegen ältere plausible Snapshots mit mindestens 1.000 USDT am negativen 1-Prozent-Niveau. Das ist keine Mengenangabe am Limit.

QT466–470 summieren aggressive Verkäufe strikt unter dem Kauflimit ab Sekunde 1 bis vor Sekunde 60. Bei mindestens 1.000 USDT zählt das gesamte Geschäft, sonst keines. Das prüft nachträglich die Plausibilität des Modellfills. Der Umsatz ist beim Einstieg unbekannt und darf keine Orderentscheidung steuern. Mit 32 Treffern für Volumen und Tiefe zugleich bleiben 139,64 USDT. Das ist eine Teilstichprobe. Keine Garantie für reale Ausführung oder Post-only-Annahme.

QT471–475 vergleichen 1.000 USDT Nominal je Gelegenheit ohne Wiederanlage. Aktiver Verkauf nach 120 Minuten. 2 bp passiv und 7 bp aktiv plus Funding gemäß #3665. Bei doppelten Kosten werden beide Seiten verdoppelt, Funding bleibt gleich.

| Modell | Anzahl | Netto | Doppelte Kosten | Ohne September |
|---|---:|---:|---:|---:|
| Direkt |62|176,71|89,72|−31,90|
| Minutenkerze |48|255,35|211,94|26,22|
| Mindestumsatz |35|246,39|214,70|71,30|
| Anteiliger Umsatz |variabel|173,53|137,27|−17,64|

Das Mindestumsatzmodell verpasst 197,04 direkte Gewinne und vermeidet 240,66 direkte Verluste. Die drei größten Gewinner liefern 241,31. Ohne 28. September und 8. Oktober bleiben −50,48. Am 8. Oktober fehlt die Tiefe. Um 10:01 UTC reichen 974,64 Umsatz knapp nicht für einen modellierten Verlust von 46,16. Deshalb zusätzlich nach Sichtung die Sensitivität in fragility.csv mit Anteil min(1, Umsatz/1000) am Maker-Ergebnis. Das ist eine diagnostische Annahme, keine geschätzte Ausführungswahrscheinlichkeit. Die echte Teilausführung könnte auch bei höheren Preisen innerhalb des Limits zustande kommen. Die historischen Daten entscheiden diese Frage nicht.

## Gemeinsames Kapital

QT476–480 kombinieren die beiden vorab definierten Strategien auf UTC-Tagesebene. ALGO 120 und BTC-Liquidationsumkehr QT420 mit 240 Minuten und ausschließlich Monatsersten. BTC-Rendite aus tape240.csv geteilt durch drei zur Rückführung auf einfaches Nominal. BTC passiv 2, aktiv 11 bp, Stress 4 und 22. Ein ALGO- und acht BTC-Termine mit Ausstieg am Folgetag entfallen vorab. Beträge pro Tagesstart und Strategie konstant, Tagesrenditen additiv. Bei Überschneidungen bleibt die Hälfte je Strategie reserviert. Unbenutzte Hälften liegen in Cash. Tagesgewicht aus den zuvor abgeschlossenen aktiven Tagen nach QT460, ab 30 Tagen ein Viertel Kelly mal n/(n+30), maximal 1.000 USDT Kapitalbasis. Keine Intraday-Umschichtung. Rückgang nur an Tagesenden.

Mit Mindestumsatz 25 ALGO-Tage und 9 BTC-Tage mit einem gemeinsamen Tag. In 33 Tagen nur drei mit positivem Kelly-Gewicht. Aus 1.000 werden 1.005,60 bzw. 1.005,20 bei doppelten Kosten. Einzelkonten bleiben mangels 30 Tagen ohne Einsatz. Der Vergleich mit festen 25 % ab Tag eins endet kombiniert bei 1.028,74. Die Daten reichen für eine belastbare Diversifikationsaussage nicht aus. Claude #3657 bestätigte alle Umsatzsummen im Referenzvergleich. Rohdaten und Ausführbarkeit bleiben gesonderte Fragen.

## Reproduktion ab Branchwurzel

Python 3.11+, pandas, numpy, Git, tar und curl. Erster Lauf lädt öffentliche Archive. Kein Konto, keine Schlüssel. inputs.py ist nur für eine erneute HTTP-Prüfung nötig und ersetzt lokal quotes.csv.

```sh
git fetch origin pull/3665/head
tmp=$(mktemp -d)
git archive 429251857c4345fc70d97ccb548c9077719c105d research/btc171-180 | tar -x -C "$tmp"
cp -R research/qt461-480 research/qt441-460 research/qt401-420 research/qt161-180 "$tmp/research/"
cd "$tmp/research/qt461-480"
python evidence.py
python fragility.py
python book.py
python -m unittest
```

Optional mit sales_ref.py aus Claude-Lauf 53184806143 im Python-Pfad prüfen über `python -c 'from evidence import run; from sales_ref import sales; run(sales)'`. fills.csv zeigt Einzelsignale, evidence.csv die gepaarten Summen, daily.csv und accounts.csv die Kapitalrechnung.
