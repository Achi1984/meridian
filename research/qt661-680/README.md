# QT661–680 · ALGO 120 bei relativer Schwäche

Vorab #3807 auf #3791 mit BTC271–280 aus #3817. Rein historische Simulation in USDT. Die Hypothese entstand nach Sichtung früherer ALGO-Ergebnisse. Die 41 bekannten Long-Signale dienen der Reproduktion. Die fünf zusätzlichen Signale sind zeitlich gebündelt. Der Vergleich mit acht Märkten im Januar bis November 2026 enthält bereits untersuchte Märkte und gemeinsame BTC-Schocks. Keine unabhängige Bestätigung.

## QT661–665 · Datensatz und Ausführung

386 SHA-256-geprüfte Binance-USD-M-Archive für aggregierte Abschlüsse und Markpreise. Signalzeit und Funding aus BTC280. Pro Auftrag 1.000 USDT Sollnominal. Ab Volumenverhältnis 5 aktive Ausführung entlang gleichgerichteter aggressiver Abschlüsse, sonst Limit 2 Basispunkte unter Open für Long bzw. darüber für Short. Abrunden für Käufe und Aufrunden für Verkäufe. Modellierte Nachkommastellen laut ticks in replay680.py, keine historische Prüfung aller Tickänderungen. Nur gegenläufiger Umsatz strikt jenseits des Limits zählt, Teilmengen möglich. Einstieg und aktiver Ausstieg nach 120 Minuten nutzen jeweils Sekunden 1 bis unter 60. Fehlende Ausstiegsmenge sperrt die betroffene Gesamtwertung und das jeweilige Portfolio. Nach einem unvollständigen ALGO-Ausstieg wurde rein diagnostisch bis vor Sekunde 300 weitergerechnet (late). Der Preis dieser Verlängerung geht in keine reguläre Wertung ein. covered_net zeigt nur vollständig abgerechnete Fälle, late_total die hypothetische Summe bei verlängertem Ausstieg, falls vollständig. Margin für solche Fälle nur bis zur regulären Ausstiegsminute. Alle 41 historischen ALGO-Long-Ergebnisse müssen inklusive Nichtausführungen mit QT660 übereinstimmen.

## QT666–670 · Kosten und Gegenproben

Aktiv 7, passiv 2 Basispunkte je Seite. Funding zum auf die Stunde gerundeten Zeitpunkt nach Start bis einschließlich Ausstieg mit Minutenopen angenähert. Positive Rate belastet Long. stress verdoppelt die Ausführungskosten. ex3 entfernt je Zeile die drei besten positiven UTC-Einstiegstage unter Stress. Gewinne sind Summen für konstantes Nominal ohne Wiederanlage. Das Tape zeigt fremde Abschlüsse. Warteschlange, eigene Marktwirkung, Rundung der Mengen, Mindestorder und reale Latenz fehlen. Ein negatives Ergebnis bleibt sichtbar.

## QT671–675 · Margin

Für jede Ausführung niedrigster Markpreis pro Minute bei Long, höchster bei Short, einschließlich ganzer Ein- und Ausstiegsminute. required ist die größte benötigte Startmargin relativ zum ausgeführten Nominal. Annahme eines isolierten linearen Kontrakts mit 0,5 % des jeweiligen Markwerts als Mindestmargin, zuzüglich Einstiegsgebühr und bis zur Minute angefallenem Funding abzüglich laufender Positionsrendite. Gleiche Position bei 3×, 5×, 10×. margin.csv weist Unterschreitungen und Puffer je Markt aus. Bei Schwellenkontakt entfällt die Rendite auf die Margin. Keine exakte Börsenliquidation, keine Staffelung, Liquidationsgebühr oder Cross-Margin. Ergebnisse im Ledger sind ungehebelt.

## QT676–680 · Portfolio und Wiederholung

capital.csv vergleicht Long und Short getrennt. ALGO allein, acht Transfermärkte mit je 1/8 Budget sowie alle neun im gemeinsamen Zeitraum mit je 1/9. Kein Ausgleich ungenutzter Anteile. Überlappende Reservierungen bilden eine gemeinsame Renditebeobachtung. Nicht ausgeführte Aufträge blockieren eine Minute, sonst 120. Nach 30 strikt abgeschlossenen Gruppen mit Ausführung wird der Anteil zwischen null und eins auf logarithmisches Wachstum geschätzt, geviertelt und mit n/(n+30) gedämpft. Kostenstress hat eigene Historie. Gemeinsame Basis höchstens 1.000 USDT oder niedrigeres aktuelles Vermögen. Vergleich mit konstant einem Viertel. Drawdown nur bei Gruppenabschluss. Kein Intraday-Risikomodell. Die Marginanalyse setzt keinen Hebel im Kelly-Portfolio ein.

Mit Python 3.12, pandas 2.2.3, numpy 2.3.5 und curl aus diesem PR in einem sauberen Arbeitsbaum ausführen.

    git fetch origin pull/3817/head
    tmp=$(mktemp -d)
    git archive f55f5e1c2e796473e6a8a41be898b78f8d0c941e research/btc171-180 research/btc271-280 | tar -x -C "$tmp"
    cp -R research/qt661-680 research/qt641-660 research/qt441-460 "$tmp/research/"
    cd "$tmp/research/qt661-680"
    python -m unittest
    python replay680.py
    python report680.py

Optional margin_ref.py aus Claude-Lauf 53200846199 in PYTHONPATH legen und den Replay über folgenden Aufruf prüfen.

    python -c "from replay680 import run; from margin_ref import breach; run(breach)"

## Befund

335 Signale, 283 Einstiege. 280 vollständig abgerechnete Positionen. 102.729 Vergleiche der Marginbedingung mit Claude (283 × 121 × 3). Bei 10× dreimal Schwellenkontakt im ALGO-Short, bei 3× und 5× kein Kontakt im regulären Fenster. Zwei unvollständige ALGO-Short-Ausstiege am 5. und 23. Februar 2026 und ein NEAR-Short am 12. Februar. Verlängerung auf fünf Minuten als Diagnose liefert −487,49 für ALGO Short. Keine Freigabe.

ALGO Long 41 von 46 ausgeführt, 26 Gewinne, +518,92 netto. +476,54 bei doppelten Kosten und +155,53 nach zusätzlichem Ausschluss der besten drei Tage. Die drei zusätzlichen Ausführungen im Dezember 2024 verlieren zusammen 5,29. Stresstest ohne Top-Tage fällt für drei von vier einzelnen Long-Jahren negativ aus. 2022 kein Einstieg Long. ALGO-Kelly handelt nur elf Gruppen, +37,49 gegenüber +129,72 beim festen Viertel mit früherem Start. Kein isolierter Nachweis eines Kelly-Vorteils.

Transfer Long +102,44 über 25 Einstiege. Doppelte Kosten +74,75 und ohne die drei besten gemeinsamen Tage −89,95. Nur 13 Zeitgruppen (Überlappungen zusammengefasst, statistische Unabhängigkeit offen). Auch mit ALGO nur 15 Gruppen. Kelly bleibt ohne Einsatz. XRP Short separat mit 19 Einstiegen und +35,87 nach beiden Belastungen ist eine Beobachtung aus vielen Vergleichen. Kein Wechsel des Primärziels.

Das Vorwärtsprotokoll in #3817 gilt unverändert. Kein Eingriff in Trading oder Betrieb.
