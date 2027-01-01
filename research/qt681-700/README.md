# QT681–700 · XRP Short im historischen Gegencheck

#3840 auf #3819 mit #3846. Reine Forschung. XRP bleibt Kandidat für den bereits definierten Vorwärtstest. Für LINK und ADA die vorliegende Short-Regel zurückstellen. XLM reagiert empfindlich auf einzelne Gewinntage. Keine Änderung der Strategien oder laufender Konten. Der Beobachtungszeitraum 2. Januar bis 31. März 2027 hat am 1. Januar noch nicht begonnen.

## QT681–685 · Ablauf und Liquidität

Je Januar bis November 2022–25. 221 Binance USD-M Tagesarchive mit Prüfsummen inklusive drei alter Problemausstiege aus 2026. QT680 unverändert, je 1.000 USDT Sollnominal. Nach 120 Minuten aktiver Rückkauf. Jeweils ab Sekunde eins bis vor Sekunde 60. Bei Relativvolumen ab fünf aktiv, sonst Verkaufslimit zwei Basispunkte über Open, gemäß QT680 aufgerundet. Nur aggressive Käufe strikt über dem Limit liefern passive Einstiegsmenge. Aktive Verkäufe bzw. Rückkäufe folgen gleichgerichteten Abschlüssen. Kosten aktiv sieben und passiv zwei Basispunkte je Seite, Funding aus BTC290. Historische Tickgrößen, Queue-Position, Marktimpact und eigene Latenz nicht verifiziert. Modellierte Abschlüsse, keine garantierten Fills.

276 Signale, 237 Einstiege einschließlich vier Teilfüllungen. Bei allen 237 reichte der beobachtete Kaufumsatz im Zeitfenster. ledger.csv enthält Zeit bis zur vollständigen Menge in Sekunden ab geplantem Ausstieg sowie verfügbare Kaufmenge geteilt durch erforderliche Stückzahl. Bei XRP maximal 14,636 Sekunden und geringstes Mengenverhältnis 36,39. Die zwei alten ALGO-Shorts vom 5. und 23. Februar 2026 erreichten die Menge erst nach 66,875 und 176,648 Sekunden. NEAR am 12. Februar nach 72,686 Sekunden. Diese drei Fälle bleiben unvollständig, late ist rein diagnostisch bis vor Sekunde 300. Keine dieser Positionen gehört zum ALGO-Long/XRP-Short-Portfolio.

## QT686–690 · Erträge und Konzentration

years.csv zeigt jedes Jahr einschließlich Nulljahren und die gemeinsame Summe in USDT bei konstantem Nominal. stress verdoppelt Gebühren samt pauschalen Ausführungskosten, ex3 entfernt zusätzlich die drei besten positiven UTC-Einstiegstage pro Zeile. Nach Sichtung der Signalhäufigkeit wurde ex2022 ergänzt, nach der Ergebnisprüfung auch ex2025. Beide sind Sensitivitätsanalysen.

| Short | Einstiege | Netto | Stress | Stress ohne Top 3 |
|---|---:|---:|---:|---:|
| XRP | 56 | 254,36 | 199,18 | 34,01 |
| XLM | 45 | 135,62 | 91,07 | −24,74 |
| LINK | 76 | −462,73 | −538,32 | −695,33 |
| ADA | 60 | −114,96 | −175,50 | −321,89 |

XRP erzielt 173,25 im Jahr 2025, rund 68 % der Nettosumme. 2023 kein Signal. Ohne 2022 verbleiben im härtesten Test +13,65. Ohne 2025 fallen die übrigen Jahre in diesem Test auf −101,60. Auswahl nach den Ergebnissen von 2026, historische Rückprüfung mit wenigen Marktphasen. Keine unabhängige Bestätigung.

## QT691–696 · Gemeinsames Budget

Gleiche Monate für beide Strategien, Dezember ausgeschlossen. Maximal die Hälfte des jeweiligen Budgets je Markt, kein Umschichten ungenutzter Anteile. Überlappungen zählen als Gruppe. Nichtausführung reserviert eine Minute, sonst 120 Minuten. Nur früher abgeschlossene Gruppen mit Ausführung zählen zur Schätzung. Viertel-Kelly aus QT460 maximiert logarithmisches Wachstum bei einem Gesamtanteil zwischen null und eins vor Viertelung, zusätzlich gedämpft mit n/(n+30). Vergleich mit fixem Viertel ab Start und ab 30 abgeschlossenen Gruppen (matched). Basis höchstens 1.000 USDT oder niedrigeres Vermögen. Anteile skalieren die simulierten PnL linear. Drawdown bei Gruppenabschluss, kein Intraday-Maximum.

portfolio.csv trennt history 2022–25 und discovery 2026 jeweils ab leerer Historie. combined schreibt beide Abschnitte fort, siehe curve.csv. Im historischen Teil 89 Gruppen, davon 59 mit positivem Kelly-Budget. Kelly +55,28 und 0,52 % Drawdown. Gleich gestartetes fixes Viertel +81,97 und 0,82 %. Geringere Exposition kann den geringeren Rückgang erklären. Kein risikogleicher Vorteil belegt. 2026 allein hat nur 24 Gruppen. In der Gesamtserie 113 Ausführungen in 113 Gruppen. Der Datensatz testet damit vor allem zeitlich wechselnde Positionen. Gemeinsame gleichzeitige Verluste sind nicht empirisch abgesichert.

## QT697–700 · Reproduktion

Python 3.12, pandas 2.2.3, numpy 2.3.5 und curl. Im Repository-Stamm dieses PR starten. Das BTC-Signalarchiv lässt sich separat gemäß #3846 prüfen.

    git fetch origin pull/3846/head
    tmp=$(mktemp -d)
    git archive 43469d86a99be56da4d0726f35b09b2702025677 research/btc171-180 research/btc271-280 research/btc281-290 | tar -x -C "$tmp"
    cp -R research/qt681-700 research/qt661-680 research/qt641-660 research/qt441-460 "$tmp/research/"
    cd "$tmp/research/qt681-700"
    python -m unittest
    python exits700.py
    python capital700.py

Alle Kelly-Gewichte in beiden Kostenszenarien gegen Claude-Lauf 53202819815 mit absoluter Toleranz 1e-10 geprüft. Optional kelly_ref.py in PYTHONPATH bereitstellen und ausführen.

    python -c "from capital700 import run; from kelly_ref import weight; run(weight)"
