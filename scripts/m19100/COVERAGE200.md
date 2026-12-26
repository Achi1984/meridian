# M19.200 · Abdeckung des Vergleichs

[Vergleichsmatrix](leaders200.csv) in fester Reihenfolge. Keine Rangfolge nach Gewinn. Die Aufnahme setzt dieselben sieben Zeitfenster und beide Kostenstufen voraus. Kein Lauf wird aufgrund seines Ergebnisses ausgewählt.

| Quelle | Enthaltene Regeln |
|---|---|
| [Früh](early185.csv) und [später](scores190.csv) | ALGO M19.153 (`algo`), Ausbruch M19.172 (`long`), 50/50 (`algo_long`), ALGO/Ausbruch/Seitwärts 50/25/25 (`combined`), Ausbruch in Bullenphasen (181), Rotation (183), Rotation mit Bestätigung (184) |
| [M19.195](scores195.csv) | Short (193), Rotation mit Warnung (194), Rotation mit Short (195) |
| [M19.200](scores200.csv) | Schnelle Phase nicht bärisch (196), positive und zunehmende Vierstundenrendite (197), über positivem Marktmedian (198), Long im stärksten und Short im schwächsten Markt (199) |

Jede der 14 Regeln hat 14 Zeilen. Frühes Binance-Fenster ab 29.01.2022 bis Ende 2023. Ab 29.01.2024 jeweils Binance und OKX bis November 2026 sowie separat bis Ende 2025 und für 2026 bis November. Die Fenster überlappen sich. Nur die fünf zusätzlichen Märkte wechseln die Börse. Der ALGO-Kern ist identisch. Jede Simulation beginnt mit 1.000 USDT, ohne Volatilitätsgrenze. Je Seite 7 bzw. 14 Basispunkte einschließlich modellierter Slippage, Funding zusätzlich.

`net` ist der Gewinn in USDT, `dd_pct` der realisierte maximale Drawdown in Prozent. `ex5` entfernt die fünf besten UTC-Verkaufswochen bei unveränderten Positionsgrößen und bleibt bei höchstens fünf aktiven Wochen leer. Das betrifft insbesondere 181 im Jahr 2026. `ex_algo`, `ex_algo_long` und `ex_183` entfernen die besten Wochen der jeweiligen Referenz.

Die ursprünglichen `pass_*`-Prüfungen verlangen positives Netto von mindestens 90 % des Referenzgewinns, keinen höheren Drawdown, einen positiven und strikt besseren Rest ohne eigene Top 5 sowie einen positiven Rest ohne Referenz-Top 5. Ein Selbstvergleich scheitert an der strikten Verbesserung. Die Prüfung verwendet die ursprünglich berechneten Werte vor Rundung. Für `long`, `combined`, 181 und 184 fehlen die Top-5-Abzüge der Rotation. Die zugehörigen Felder bleiben leer. Die Matrix vergibt keine neue Freigabe.

## Frühere Kandidaten außerhalb dieser Matrix

- Im [Vergleich M19.155](ranking155.csv) lag 153 bei ALGO Adaptive vor 151, 152 und der Kontrolle. Nur 153 liegt in den gemeinsamen Zeitfenstern vor. Frühere OI-, Adaptive- und Recovery-Läufe sowie abweichende Ausstiegsregeln haben keine vollständigen vergleichbaren Kontoläufe.
- Im [Vergleich M19.170](ranking170.csv) führte 153+P mit fünf von sechs historischen Prüfungen vor 161 mit vier und 153 mit drei. [Früh](early170.csv) brachte 153+P bei 14 Basispunkten 75,95 USDT, ohne Top 5 −223,74 USDT. Der ursprüngliche Test ab 2024 endete am 20. Dezember 2026. [84 zusätzliche ALGO-Kontoläufe](exits200.csv) kürzen nun auch diese Regeln auf November. Der unveränderte Kern wird je Fenster nur einmal gerechnet. Reproduktion mit `python exits200.py /tmp`.
- Das [Dreierkonto M19.175](scores175.csv) enthielt einen Short. Trotz identischem Namen `combined` ist es ein anderes Konto als die spätere Variante mit Seitwärtsregel. Für diese ältere Kombination, den damaligen Short, Reservekonten, die dynamischen Gewichte und Volatilitätsgrenzen aus [M19.180](scores180.csv) fehlen frühe oder börsenübergreifende Vergleichsläufe.
- [Kanalmodelle](channel190.csv) sind separate Einzelmarktkonten mit möglichen Zwangsschließungen. Öffentliche Journale und Signalrekonstruktionen liefern keine vergleichbaren Kontobücher.

## Reproduktion

Im Verzeichnis der vier Ergebnisdateien `python leaders200.py` und `python -m unittest test_leaders200` ausführen. Der Abgleich verwirft doppelte Schlüssel, fehlende Pflichtläufe und widersprüchliche gemeinsame Kontrollergebnisse. Die Tests erzeugen ihre Prüfdaten für 196–199 ausschließlich in temporären Verzeichnissen.
