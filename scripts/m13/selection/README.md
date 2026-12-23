# M13.11 bis M13.15 · Auswahl und Short-Squeezes

[Vorabregeln #2349](https://github.com/Achi1984/meridian/issues/2349) · [Kontomodell #2348](../risk/README.md) · [Claude #2350](https://github.com/Achi1984/meridian/issues/2350) · [Altersgruppen und Trendvergleich](trend.md)

**Keine Variante freigeben.** Bekannte historische Stichprobe bis November 2026. Die Auswertung hat keine Orderfunktion, keine Zeitpläne und keinen Anschluss an Paperkonten. 2027 bleibt reserviert.

## M13.11 und M13.12

549 vollständig dokumentierte Tag-60-Shorts im Modell von #2348. Start mit jeweils 1.000 USDT, drei Plätze, Korrelation und Risikostufen unverändert, Volatilitätsstopp, maximal 120 Stunden. Die sechs Basisläufe stimmen bei Anzahl, Netto, maximalem Rückgang, schlimmstem Verlust, Ergebnis ohne fünf beste Wochen und Zahl der Budgetüberschreitungen mit dem Archiv überein.

| Auswahl | Trades | Netto USDT | Rückgang | Risiko überschritten | Schlechtester Trade | Stress USDT |
|---|---:|---:|---:|---:|---:|---:|
| Alphabetisch | 384 | +22,92 | 9,30 % | 53 (13,80 %) | −8,32 | −97,95 |
| Tiefe | 382 | +11,92 | 10,01 % | 52 (13,61 %) | −8,33 | −109,93 |
| Sperre | 357 | −6,47 | 9,57 % | 48 (13,45 %) | −8,10 | −92,64 |
| Beides | 355 | −13,04 | 9,72 % | 46 (12,96 %) | −8,09 | −102,56 |

10 Basispunkte je Seite inklusive modellierter Slippage. Stress verdoppelt die Kosten und zieht die fünf besten positiven Einstiegswochen des teureren Laufs ab, ohne Kapital neu zu verteilen. accounts.csv enthält auch die Einzelstarts bis Ende 2023 und ab 2024. Über den Jahreswechsel reichende Trades zählen nur im Gesamtlauf. Alle Varianten sind ab 2024 negativ.

- Tiefe sortiert nur gleichzeitige Signale nach der kleineren Orderbuchseite bei ±1 % im letzten vollständigen Snapshot des Vortags. Fehlende Werte kommen zuletzt, Gleichstand alphabetisch. 32 bisherige Trades entfielen, 30 neue brachten −20,43 USDT.
- Die Sperre greift vor der Platzvergabe bei positiver Veränderung des Open Interest am Vortag von 00 bis 23.45 Uhr UTC und negativer letzter Fundingrate innerhalb der vorherigen 24 Stunden. Sie sperrt 39 Signale und separat 8 mit fehlenden Daten. Das ist eine Risikohypothese. Eine tatsächliche Zwangseindeckung lässt sich damit nicht identifizieren.
- Nachträgliche Zerlegung in attribution.csv. Unter den 39 gesperrten Signalen waren 30 tatsächlich eingegangene Basispositionen mit +52,21 USDT. Fünf weitere Trades mit Datenlücken hätten −8,14 USDT gebracht. 14 Nachrücker erzielten +0,77 USDT. Positionsgrößen und weitere Verdrängung erklären den Rest. Bei BLUR am 27.06.2023 lag das Funding bei +1 Basispunkt. Der Verlust blieb in allen vier Varianten bestehen.
- Bei der Sperre sank die Summe der Verlustanteile über dem geplanten Budget von 13,32 auf 8,35 USDT. Das ist kein Beleg für eine zuverlässige Risikoverbesserung. Bei den Größen wirken auch veränderte Kontostände und Drawdown-Stufen mit.

## M13.13 · Wie stabil sind die Gewinne?

262 Kalenderwochen einschließlich Nullwochen ab Montag 29.11.2021, Eintritte bis November 2026, Zuordnung des gesamten Ergebnisses zur Einstiegswoche. Zirkuläre Vierwochenblöcke, 10.000 gepaarte Ziehungen mit Seed 1313. uncertainty.csv enthält Perzentilintervalle der Ergebnissummen und der Differenzen zur Basis. Für die drei Differenzen zusätzlich Bonferroni mit 98,33 % je Vergleich.

Die fünf besten Wochen lieferten 28,99 % der Summe aller positiven Wochen im Basiskonto. Ohne diese fünf blieben −97,45 USDT schon bei einfachen Kosten. Das 95-%-Intervall für die Netto-Summe reicht von −160,72 bis +209,44 USDT. Alle drei korrigierten Differenzintervalle schließen null ein. Ein stabiler Vorteil ist nicht belegt. Der Bootstrap verwendet realisierte Wochen und simuliert den Kontopfad nach dem Umsortieren nicht neu. Er korrigiert weder frühere Strategieauswahl noch Marktstrukturbrüche.

## Reproduktion

Python 3.12, NumPy 2.3.5 und pandas 2.2.3. Hier im Verzeichnis ausführen. DATEN entspricht dem Eingabeordner aus #2348 plus events2329.csv aus den acht Teilen von #2329. Historische Actions-Artefakte können ablaufen.

- `python study.py DATEN` schreibt accounts.csv, entries.csv, weeks.csv und uncertainty.csv. `python attribution.py DATEN` zerlegt die Differenzen.
- `python trend.py DATEN` erzeugt die separaten Ereignisvergleiche ohne Kontolimits. Siehe trend.md für Details.
- `python -m unittest` und `python audit.py` prüfen die Archive offline. Optional `python audit.py DATEN REFERENZ` mit dem Verzeichnis der selection.py aus Claude-Lauf 51442802598. 397 Tagesgruppen × 4 stimmten überein. Die Referenz prüft Auswahl und Reihenfolge vor Kontolimits, keine unabhängige Simulation der Ausführungen.
