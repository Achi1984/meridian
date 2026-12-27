# M20.56–60 · RE134 und gemeinsames Konto

**56 – Gegenprüfung.** Die 143 Monatsziele für RE134 sind in [#2898](https://github.com/Achi1984/meridian/blob/c28b9ca54ccaf4058395e75e0ddfefefc7154d4d/research/re131140/targets.csv) und [#2916](https://github.com/Achi1984/meridian/blob/a7a2e338704ce06665c7c3677e5b9bf48c60704e/research/re141150/targets.csv) identisch. core56.csv ordnet 550 Krypto-Buchungen je Kostensatz der jeweils letzten ETF-Zielquote vor dem UTC-Verkaufstag zu. Reine Beschreibung, keine Einstiegsregel. Selbst bei 75 % ETF-Zielquote wechselte die Summe der beiden Krypto-Halbkonten bei 14 bp von −109,35 USDT auf +693,63 USDT. Die Stichproben umfassen 41 bzw. 231 Buchungen.

**57 – RE134 separat.** Der vorhandene Datenbestand und die unveränderte Engine aus #2898 reproduzieren das dortige RE134-Endergebnis 2020–Nov. 2026 bei Ersttermin auf 0,000001 USD genau. Je 1.000 USD neu gestartet im ersten handelbaren US-Termin der M20-Fenster, Originalkosten der RE-Engine. Handelsbörsentage und Gebühren sind in core56_re134.csv dokumentiert. Die Spalte OKX bezeichnet das jüngere Fenster, keinen Ausführungsort.

| Kostenstress | Netto USD | Max. Rückgang | Ohne beste fünf Wochen USD |
|---|---:|---:|---:|
| 31.01.22–29.12.23 | +93,51 | 5,63 % | −11,10 |
| 29.01.24–30.11.26 | +385,68 | 7,87 % | +194,11 |

**58–60 – Gemeinsamer Vergleich gesperrt.** Das vorhandene fx.csv ist DEXUSEU (EUR/USD). Für ein gemischtes Konto fehlen zeitgleiche USDT je USD und RE134-Bewertungen an sämtlichen UTC-Tagesgrenzen einschließlich Wochenenden. Die monatlichen Zielquoten ersetzen keine Renditen. Keine Annahme eines festen Wechselkurses.

compare verlangt tägliche Nettorenditen inklusive offener Positionen in Originalwährung auf jedem Tag der beiden Prüffenster und Wechselkurse an beiden Intervallgrenzen. Es berechnet je Fenster und Gebührenstufe 60/20/20, Rotation und ALGO jeweils zur Hälfte sowie RE134 allein. Für jedes Modell einmal mit festen Anfangsgewichten und einmal monatlich zurückgesetzt. 1.000 USDT, externe Transferkosten von 7 bzw. 14 bp auf Umsätze zusätzlich zu den internen Kosten. Wochenbeiträge aus Änderungen des Liquidationswertes. Die sechs automatischen Tests nutzen synthetische Eingaben.

## Wiederholung

1. Im Verzeichnis der Original-Engine research/re131140 mit vorgelagerten RE-Modulen, lokalem Cache und Abhängigkeiten gemäß #2898 in separatem Python-Prozess ohne M20-PYTHONPATH ausführen. `python /pfad/zu/core56.py --re134` liefert core56_re134.csv. Keine Netzwerkabfragen.
2. Beide verlinkten targets.csv als 2898.csv und 2916.csv im Zielordner speichern. Mit dem M20-Modul aus #2929 im PYTHONPATH liefert `python core56.py ZIELORDNER FLOWS_ORDNER` die Datei core56.csv auf der Standardausgabe. Flussdaten wie in #2929. `python -m unittest test_core56` im Modulverzeichnis.
