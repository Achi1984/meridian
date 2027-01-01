# QT481–500 · Teilausführungen und gemeinsames Kapital

Vorab #3668. Januar bis November je Jahr, Binance USD-M. Bekannte Historie, keine neue Freigabe. Bei ALGO 120 im positiven BTC-Regime ist der jeweils beste Tag größer als der gesamte Periodengewinn. Der zusätzliche Marktvergleich #3677 unterstützt keine Ausweitung.

## Ausführung

| Jahr | Termine | voll / teilweise | Netto | Doppelte Kosten | Ohne besten UTC-Einstiegstag |
|---|---:|---:|---:|---:|---:|
|2024|119|96 / 6|156,14|66,72|−29,89|
|2025|86|64 / 6|82,88|23,14|−134,35|
|2026|62|35 / 13|173,53|137,27|−19,70|

QT481–485 prüfen 159 Tagesarchive mit Prüfsummen, 267 Termine und den gemeinsamen Kalender aus BTC180. Je 1.000 USDT geplantes Nominal. Order eine Minute nach Signal. Keine Nachholung. Nur aggressive Verkäufe strikt unter dem Kaufpreis ab Sekunde 1 einschließlich und vor Sekunde 60. Fehlende Archive bleiben unbekannt.

QT486–490 setzen den Anteil auf den kleineren Wert aus eins und Umsatz geteilt durch 1.000. Die anteilige PnL enthält dieselbe Skalierung für Gebühren und Funding. Ein- und Ausstieg 2/7 bp, zusätzlich verdoppelt. Der Vergleich in years.csv zeigt Direktkauf, Kerzenmodell, starre Umsatzgrenze und anteiliges Modell. Letzteres ergibt 412,54 USDT summiert bei unverändertem Nominal. Kein Kontozuwachs mit Wiederanlage. Das Modell unterstellt, dass wir diesen Umsatz nutzen könnten. Weder Warteschlange noch exakter Spread oder reale Fills sind nachgewiesen. Die Umrechnung gilt für diese Auftragsgröße.

QT491–495 prüfen die Konzentration ohne die drei größten Beiträge und ergänzend ohne den besten Einstiegstag (days.csv). Der 29.11.2024, 10.10.2025 und 28.09.2026 tragen zusammen 596,48 USDT bei. Ohne sie bleiben −183,94. Diese rückblickende Diagnose liefert keine Datumsregel. Claude #3669 bestätigte alle 534 anteiligen Ergebnisse, einschließlich Kostenstress.

## Portfolio 2026

QT496–500 vergleichen ein eigenes 2026-Szenario auf identischer Kerzenbasis für ALGO, ADA und XLM. Die Teilausführungsreihe für ALGO ist davon getrennt. Es fehlen vergleichbare Umsatznachweise für die beiden anderen Märkte. Alle drei nutzen den positiven BTC-Zustand und dieselbe 120-Minuten-Regel. Je Markt ist ein Drittel des Positionsbudgets reserviert. Ungefüllte Limits binden eine Minute, sonst 120 Minuten. Bei identischem End- und Startzeitpunkt endet die Reservierung zuerst. Das Ergebnis zählt für Kelly erst nach diesem Zeitpunkt.

Überlappende Reservierungen bilden zusammenhängende Gruppen mit unverändertem Budget. Nach 30 zuvor vollständig abgeschlossenen Gruppen mit mindestens einer Ausführung gilt das empirische Viertel-Kelly aus QT460 mit n/(n+30) auf höchstens 1.000 USDT Kapitalbasis. Die Rendite einer Gruppe summiert die USDT-Beiträge geteilt durch 3.000. Schattenhistorie auch bei Gewicht null. Maximale Rückgänge nur an Gruppenenden.

162 Signale, 123 modellierte Ausführungen, 126 Gruppen, davon 25 mit gleichzeitigen Reservierungen und maximal drei Märkte. Aus 1.000 USDT werden 1.007,89 bei 21 gewichteten Gruppen und 997,41 bei doppelten Kosten mit fünf gewichteten Gruppen. Feste 25 % ab Anfang ergeben 1.015,32 und 1.006,03. Die Kosten verändern auch die künftigen Gewichte. Kein stabiler Vorteil.

## Reproduktion ab Branchwurzel

Python 3.11+, pandas, Git, tar und curl. Daten aus #3677 und dessen Basis. Erster Lauf lädt öffentliche Archive. Ohne API-Schlüssel.

```sh
git fetch origin pull/3677/head
tmp=$(mktemp -d)
git archive b6bb35e3c3afb90bd0a60a622b70e9fdfa73bf6d research/btc171-180 research/btc181-190 | tar -x -C "$tmp"
cp -R research/qt481-500 research/qt461-480 research/qt441-460 research/qt161-180 "$tmp/research/"
cd "$tmp/research/qt481-500"
python partial500.py
python days500.py
python portfolio500.py
python -m unittest
```

Optional mit partial_ref.py aus Claude-Lauf 53186511476 im Python-Pfad prüfen über `python -c 'from partial500 import run; from partial_ref import partial; run(partial)'`.
