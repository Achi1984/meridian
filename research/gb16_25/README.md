# GB16–25 | Welcher Short erhält den freien Platz?

**Entscheidung: GB18 verwerfen. Keine Freigabe.** Die stärkste 15-Minuten-Schwäche schnitt in allen drei Fenstern schlechter ab als die alphabetische Auswahl und der Median der zufälligen Konten. Im November 2024 und 2025 war schon das mittlere Bruttoergebnis je Trade negativ. Im November 2026 reichten 8,16 Basispunkte brutto nicht für die Ausführungskosten.

[Methodik und Reproduktion](METHOD.md) · [Monatsergebnisse](annual.csv) · [Gleichgewichtete Mittel](equal.csv) · [Vorabplan](https://github.com/Achi1984/meridian/issues/2900)

## GB16 bis GB19

Unabhängige November-Konten mit je 1.000 USDT, ungehebelt, ein Platz. Netto nach modellierten Handelskosten und historischen Fundingraten. Die drei Monate bilden keine durchgehende Mehrjahreshistorie. November 2026 war bereits bekannt. Alle 100 ausgewählten Symbole je Monat wurden eingelesen. Im November 2024 hatte UNFI trotz vorhandenem Archiv kein Volumen und erzeugte kein Signal.

| November | Schwächster zuerst | Alphabet | Umsatz | Zufallsmedian | Anteil Zufall schlechter als GB18 | Trades GB18 |
|---|---:|---:|---:|---:|---:|---:|
| [2024](result2024.json) | 308,32 | 345,67 | 420,69 | 389,87 | 9,08 % | 495 |
| [2025](result2025.json) | 526,30 | 891,69 | 713,98 | 782,27 | 4,16 % | 274 |
| [2026](result2026.json) | 872,32 | 1.073,36 | 940,50 | 1.029,21 | 10,92 % | 147 |

Kontopfade [2024](path2024.csv), [2025](path2025.csv), [2026](path2026.csv). Spalten signal, start und end in UTC-Minuten seit Unix-Epoche. Renditen als Dezimalzahlen. 30.000 zufällige Zuteilungen auf denselben Kursen sind keine 30.000 unabhängigen Marktperioden.

174.896 Signale ergaben 36.051 unterschiedliche Einstiegsminuten. In 21.614 Minuten standen mehrere Coins zur Auswahl. Die Renditedifferenz der schwächsten gegenüber der mittleren Wahl innerhalb dieser Minuten betrug +1,25 / −4,76 / −16,65 Basispunkte. Unter den tatsächlich angenommenen 916 Trades hatten 565 Konkurrenz. Im Jahr 2024 war der direkte Vergleich leicht positiv, aber die Folge später freier Plätze nachteilig. Ein gemeinsamer BTC/ETH-Abzug ändert die Rangfolge nicht.

## GB17 und GB20 bis GB23

Endwert in USDT im arithmetischen Mittel der drei unabhängig gestarteten Konten. In jeder Spalte gilt dieselbe Regel ohne Optimierung. Der Ausschluss der besten fünf erfolgt pro Monat.

| Regel | Basis | Doppelte Kosten | Ohne beste fünf |
|---|---:|---:|---:|
| GB18 schwächster Coin | 568,98 | 387,54 | 523,62 |
| GB17 zusätzlich schwächer als BTC und ETH | 628,05 | 368,25 | 577,94 |
| GB20 Long nach Fehlausbruch | 537,15 | 345,92 | 494,17 |
| GB21 steigendes Vorvolumen | 491,34 | 341,36 | 452,31 |
| GB22 passiver Einstieg | 811,37 | 598,25 | 744,94 |
| GB23 kein Short bei Käufermehrheit | 478,00 | 321,27 | 440,04 |

GB22 modelliert 968 Ausführungen bei 4.440 Versuchen. Der simulierte Gewinn von 4,36 % im November 2026 fiel bei doppelten Kosten auf −16,28 %. GB23 vergleicht aggressives Kaufvolumen als Warnsignal. Die Stopquote mit Warnung war 2024 niedriger und 2025 sowie 2026 höher, ohne stabile Verbesserung durch Ausschluss.

## GB24 und GB25

[DSR und Drift](dsr.json) · [Korrelation 2015–19](train_corr.csv) · [Korrelation 2020–November 2026](later_corr.csv)

Alle 66 Paare aus zwölf Vergleichsreihen überschritten in beiden Abschnitten die Korrelationsgrenze 0,7. Die kleinsten Werte lagen bei 0,833 und 0,818. RE126 blieb als einziger Vertreter mit einer geschätzten Deflated Sharpe Ratio von 0,869 bei 41 beziehungsweise 0,762 bei 130 angenommenen Versuchen. Kein Kandidat erreichte 0,90. Weder Live- noch Paperfreigabe.

## Gegenprüfung

Zwölf lokale Tests. Die Referenz von Claude bestätigte alle 36.051 Auswahlen. Die Copilot-Referenzen prüften 108.153 Eingangsdaten für die drei Belegungsregeln und 174.896 Volumenvergleiche. Wiederholte Auswertung auf den Signaltabellen erzeugte drei identische Ergebnisdateien. 603 Archivprüfsummen in [inputs.sha256](inputs.sha256).

## GB22 Ausführungsstichprobe

[2024](tape2024.json) · [2025](tape2025.json) · [2026](tape2026.json). Für die erste Order an jedem der 78 aktiven Tage waren aggregierte Börsentrades verfügbar. Bei 12 der 14 modellierten Fills reichte der aggressive Umsatz oberhalb des Limits im Kontrollfenster aus. RAYSOL und W blieben unter 1.000 USDT. Für 1000CAT zeigte das Aggregat einen tieferen ersten Kurs als die Kerze und ergab einen weiteren möglichen Fill. Ohne eigene Orders und Position in der Warteschlange bleibt die tatsächliche Ausführungswahrscheinlichkeit offen.
