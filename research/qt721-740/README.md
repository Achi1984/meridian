# QT721–740 · Positionsgröße, verfügbare Menge und BTC-Phase

Vorab #3899 auf #3878 mit BTC310 aus #3904. Stand 1. Januar 2027. ALGO Long und XRP Short bleiben unverändert. Kein Eingriff in Trading, iOS oder Betrieb. Das Protokoll aus #3817 beginnt am 2. Januar 2027. Im aktuellen Block liegen noch keine Vorwärtsdaten aus diesem Zeitraum vor.

## QT721–725 · Größenvergleich

Je Januar bis November 2022–25. 1.000 USDT Startkapital. Nach 30 abgeschlossenen Gruppen bleiben 59 historische Ausführungen. Die 24 des Auswahljahres 2026 laufen separat ausgewiesen mit fortgeschriebenem Kontostand weiter. Keine neue Optimierung. Jeder Markt darf die Hälfte des jeweiligen Budgets nutzen. Basis ist der niedrigere Wert aus aktuellem Kontostand und 1.000 USDT. Das feste Viertel nutzt 25 % vor Halbierung. Volatilitätssteuerung multipliziert es mit dem kleineren Wert aus eins und 2 % geteilt durch die Standardabweichung der letzten 20 täglichen BTC-Logrenditen. Die 2 % sind eine vorab gewählte Modellannahme. Kelly verwendet die historischen, vor Einstieg verfügbaren Gewichte von QT700 für die jeweilige Kostenstufe. Es wird nicht auf den neuen Ausführungen neu geschätzt.

| Variante bei 1× | Netto USDT | Doppelte Kosten | Max. Rückgang mit Minutenextremen |
|---|---:|---:|---:|
| Viertel-Kelly | 53,30 | 48,35 | 1,03 % |
| Volatilitätssteuerung | 68,00 | 61,96 | 1,27 % |
| Festes Viertel | 79,12 | 71,52 | 1,49 % |

Die Varianten haben unterschiedliche Expositionen. Die mittlere Variante geht weniger Risiko ein als das feste Viertel und mehr als Kelly. Daraus folgt kein risikobereinigter Vorteil.

## QT726–730 · Phasen und Verlustkonzentration

audit.csv reproduziert alle 126 Signale aus #3875, davon 113 mit Ausführung. diagnostics.csv und shared.csv verwenden diese ursprünglichen 1.000 USDT Sollnominal je Signal vor dem Größenvergleich. Historisch 89 Einstiege. Bei doppelten Kosten ohne die drei besten positiven UTC-Einstiegstage pro Gruppe (ex3) liefert ALGO in Seitwärtsphasen −23,57 und in Trendphasen +8,03. XRP liefert +30,95 bzw. −107,34. Mit Beschleunigung ALGO +48,13, XRP −64,62. Mehrere abhängige Vergleiche und kleine Gruppen. Kein gemeinsamer Ausschlussfilter. Ergebnisse 2026 sind durch die Marktauswahl vorbelastet.

Einstiegsdatum in UTC, Wochen Montag bis Sonntag. Über 71 aktive Tage und 47 aktive Wochen keine gemeinsame Belegung. Von 25 aktiven Monaten nur einer mit beiden Strategien. Fehlende gemeinsame Verluste belegen keine Absicherung. Der schlechteste gemeinsame Tagesbetrag beträgt −56,65 USDT, mit nur einer aktiven Strategie.

## QT731–735 · Ausführung und Margin

137 SHA-256-geprüfte Binance-USD-M-Archive zu aggregierten Abschlüssen und Markpreisen. 108.686 beobachtete Abschlüsse innerhalb der Zeitfenster. Jeweils Sekunden 1 bis unter 60 zum Einstieg und 120 Minuten später zum Ausstieg. Im einzigen geteilten Zeitfenster vor Kelly-Start trifft ein aktiver Short-Einstieg auf den Rückkauf des Vorgängers, also verschiedene Aggressorseiten. Limit zwei Basispunkte besser als Open und auf Tick gerundet. Nur gegenläufiger Umsatz strikt jenseits des Limits zählt. Ab fünffachem Volumen gegenüber Median aktive Ausführung entlang gleichgerichteter Abschlüsse. Aktive Ausstiege stets auf die tatsächlich eingegangene Stückzahl. 2 bzw. 7 Basispunkte je passive bzw. aktive Seite. Im Stress verdoppelt, Funding unverändert. Unvollständige Ausstiege oder Kontakt mit der angenommenen 0,5-%-Marginschwelle brechen die Auswertung ab.

results.csv enthält je Variante, Kostenstufe und Hebel das Auftragsvolumen, Teilfüllungen, Nettosumme und Rückgang in Prozent. execution.csv enthält die Einzelpositionen. Bei gleichem Marginbudget multipliziert der Hebel den Zielbetrag. Intraday-Stress wie QT720 mit günstigem vor ungünstigem Minutenextrem, einschließlich Einstiegs- und Ausstiegsminute. Keine echte Tickreihenfolge. dd in execution.csv ist der Rückgang während dieser Position vom bis dahin höchsten Kontowert. Für discovery ist nur die fortgeschriebene Gewinnsumme und kein isolierter Drawdown ausgewiesen.

Historische Teilfüllungen bei normalen Kosten für Kelly, Volatilität und fixes Viertel in dieser Reihenfolge. Bei 3× jeweils null, 5× null/eins/eins und 10× eins/drei/vier. Am 4. Februar 2025 um 20:01 UTC waren nur 481,43 USDT für den passiven ALGO-Einstieg modellierbar. Alle Ausstiege hatten genügend beobachtete Menge. Die Ausführung mit neuen Mengen erklärt die Abweichung zur linearen Skalierung in QT720. Eigene Warteschlangenposition, Marktwirkung, Latenz, Mindestmengen und exakte Liquidationsregeln fehlen. Keine Hebelfreigabe.

## QT736–740 · Reproduktion

Python 3.12, pandas 2.2.3, numpy 2.3.5 und curl. Aus dem Stamm dieses PR in einem sauberen Arbeitsbaum ausführen.

    git fetch origin pull/3904/head
    tmp=$(mktemp -d)
    git archive ca019a9799fbd7b5135916365033287d8a2955c6 research/btc171-180 research/btc291-300 research/btc301-310 | tar -x -C "$tmp"
    cp -R research/qt721-740 research/qt701-720 research/qt681-700 research/qt661-680 research/qt641-660 "$tmp/research/"
    cd "$tmp/research/qt721-740"
    python -W error -m unittest
    python replay740.py
    python attribution740.py

Aktive Käufe und Verkäufe mit fill_ref.py aus Claude-Lauf 53207073526 geprüft. Nach dem Replay optional mit Referenz im PYTHONPATH wiederholen.

    python -c "from replay740 import run; from fill_ref import take; run(take)"
