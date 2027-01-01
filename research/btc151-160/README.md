# BTC151–160 · Wann lohnt sich Warten bei ALGO 120?

#3631 · Forschungsstand ohne Anbindung an Orders oder Betrieb. Die Historie wurde schon ausgewertet. Keine unabhängige Bestätigung, keine Parameterwahl anhand der Ergebnisse.

## Spezifikation

- BTC151 übernimmt die 159 Long-Termine aus BTC20 (Binance USD-M Januar bis November 2026). BTC152 nutzt den letzten vorher bekannten strikten BTC-Ausbruch über die vorigen 20 Tageseröffnungen bis zum Gegenbruch. BTC153 behält alle Termine als Kontrolle. Keine Ersatztrades.
- BTC154 vergleicht den Marktpreis eine Minute nach Termin mit einem um 2 Basispunkte niedrigeren Limit, auf 0,00001 nach unten gerundet. Nur ein strikt tieferes Tief in dieser Minute zählt. BTC155 lässt den Auftrag danach ersatzlos verfallen. Die Simulation unterstellt sofortige Platzierung und vollständige Ausführung beim Durchhandeln. Keine Warteschlange, Teilausführung oder Latenzmessung.
- BTC156 verkauft aktiv nach 120 Minuten ab Referenzeröffnung. BTC157 prüft separat nach 60 Minuten, ob der Eröffnungskurs unter dem jeweiligen Kaufpreis liegt, und verkauft dann in Minute 61. BTC158 modelliert 7 bp je aktive und 2 bp je passive Seite sowie verdoppelte Kosten. Funding folgt der kumulierten QT161-Reihe je Einheit mal Stückzahl.
- BTC159 zerlegt den Vorteil in Auslassungen, Preis samt eventueller Exitänderung und Gebühren. BTC160 prüft Konzentration und Viertel-Kelly separat pro Szenario. Erst ab 30 strikt zuvor abgeschlossenen Ausführungen wird das kleinere von 1.000 und Kontowert mit Viertel-Kelly und n/(n+30) gewichtet. Keine gemeinsame Kapitalzuteilung.

## Ergebnis

Summen in USDT bei je 1.000 USDT Nominal ohne Wiederanlage. Siehe summary.csv, ledger.csv und audit.csv.

| Auswahl | Ausführungen | Taker | Maker |
|---|---:|---:|---:|
| Alle, 120 min |122/159|−342,23|−97,80|
| BTC aufwärts, 120 min |48/62|176,71|255,35|
| BTC aufwärts, früher Ausstieg möglich |48/62|132,45|208,49|

Im Aufwärtstrend kosten drei verpasste Gewinner 34,20 und elf vermiedene Verluste sparen 77,16. Bei den 48 Ausführungen steigen 219,66 mit besserem Preis auf 231,35 und mit Gebührenvorteil auf 255,35. September liefert 229,12. Ohne diesen Monat bleiben 26,22 und bei doppelten Kosten −3,52. Ohne die drei größten Gewinner bleiben bei normalen Kosten 14,04. Im Kelly-Schattenvergleich enden 1.000 bei 1.027,89 (11 gewichtete Maker-Trades) bzw. 1.023,74 (14 aktive). Kein belastbarer Freigabegrund.

## Reproduktion ab Branchwurzel

Python 3.11+, pandas, numpy, curl, Git und tar. Die Eingaben aus #3630 isoliert dazulegen. Für die Minutenarchive ist beim ersten Lauf Netzwerkzugriff erforderlich.

```sh
git fetch origin pull/3630/head
tmp=$(mktemp -d)
git archive b57acb45ce2789d566a077ac46e0e58a3a105838 research/qt161-180 | tar -x -C "$tmp"
cp -R research/btc151-160 research/btc11-20 research/btc-lead "$tmp/research/"
cd "$tmp/research/btc151-160"
python algo160.py
python audit160.py
python -m unittest
```

Der unabhängige Fill-Vergleich mit Copilot #3635 stimmte an allen 159 Terminen überein. Mit passive_ref.py im Python-Pfad erneut prüfbar über `python -c 'from passive_ref import passive; from algo160 import run; run(passive)'`.
