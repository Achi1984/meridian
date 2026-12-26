# M18.21 · Welche Rolle spielt die Vergabe der drei Plätze?

Isolierte Forschung. Nicht mergen oder aktivieren. Vor Datenzugriff Datum Europe/Vienna prüfen, ab 01.01.2027 ohne Auswertung abbrechen. Keine Daten aus 2027. Vorabplan #2555, Referenz #2557, auf #2554 und der Kontoimplementierung #2550. Alle Zeiträume sind aus früheren Untersuchungen bekannt.

## Entscheidung

Keine Änderung der Platzvergabe. Eine systematische Überlegenheit der alphabetischen Reihenfolge lässt sich nicht nachweisen. Die Reihenfolge beeinflusst die Streuung erheblich. Für die beobachteten Short-Gewinne ist die Gewichtung der Einstiegstage wichtig. Eine isolierte Signalwirkung ist damit nicht bewiesen.

| Short in USDT | 2021–23 | 2024–26 | 2× früh | 2× spät | Ohne beide früh | Ohne beide spät |
|---|---:|---:|---:|---:|---:|---:|
| A alphabetisch | 76,89 | 71,81 | −24,85 | 22,42 | −103,95 | −162,29 |
| R Zufallsmittel | 72,85 | 90,81 | 34,58 | 17,68 | −97,97 | −96,08 |
| U Umsatz | 59,89 | 71,99 | 29,12 | 36,79 | −132,95 | −92,62 |
| G Gleichgewichtung | 94,13 | 92,06 | 21,04 | 9,68 | −81,86 | −141,35 |

Ohne beide streicht die Vereinigung der fünf besten positiven Einstiegswochen und der zehn besten positiven Trades bei normalen Kosten. Keine Neubelegung. Im frühen Zeitraum sinkt der Anteil positiver Zufallspfade von 96,41 auf 0,37 Prozent, später von 88,31 auf 7,29 Prozent. Alle Long-Verfahren verlieren im Mittel. Die zufällige Reihenfolge ist eine Kontrollverteilung auf denselben historischen Kursen. Ihre Streuung ist kein Konfidenzintervall für zukünftige Renditen.

A minus R beträgt bei normalen Kosten +4,04 und −19,00 USDT. Die Tagesbeiträge von A betragen +61,13 und +68,71. Die erste Differenz ist in beiden Zeiträumen absolut kleiner. Bei doppelten Kosten dreht sich das früh um. In der Frühperiode liegt das Short-Einzelmittel bei −0,63 Prozent, bei gleich gewichteten Tagen +0,45 Prozent. Später ergeben sich +0,44 und +0,58 Prozent. Die Verteilung des eingesetzten Nominals auf Tage ist selbst durch freie Plätze, Größe und Verlauf bedingt. Diese Beträge erlauben keine kausale Rangordnung.

## Daten und Konten

Binance USD-M, 01.12.2021–25.12.2023 sowie 01.01.2024–24.11.2026. Mindestens 20 Prozent Verlust über 30 Tage. Historischer Top-200-Korb nach Umsatz D−8 bis D−2, bisherige Ausschlüsse und sechs Tage Abstand pro Symbol vor Beschränkung auf Rang 31–200. Später delistete Coins enthalten. 1.290 fehlende Betahistorien und 151 unvollständige Fälle von 16.568 entfallen. Auslaufende Kontrakte können unterrepräsentiert sein. BTC-Phase bei Eintritt nach Rendite D−31 bis D−1, 1 Bulle ab +10 Prozent, 2 Bär bis −10 Prozent, 3 seitwärts. Phase 0 gesamt. Frühe Bullengruppe nur 210 Signale an 60 Tagen. Konten laufen phasenübergreifend.

Je 1.000 USDT, drei Plätze, 100 USDT Nominalgrenze pro Position, 50 Prozent Margin. Stopprisiko je Position 0,5 Prozent, gesamt 1,5 Prozent. Risiko bleibt bis Austritt reserviert. Absolute Korrelation ab 0,70 oder unbekannt blockiert. Halbes/Viertelrisiko ab 5/10 Prozent Rückgang. Tagesstopp 3 Prozent, Gesamtstopp 15 Prozent. M13.44-Pfade mit historischer Finanzierung, minutengenauen Ausstiegen, Stopp, Teilgewinn, Gewinnsicherung und höchstens 120 Stunden. Bei 2× wird die Handelskostenrate verdoppelt, Funding und 0,5 Prozent zusätzlicher Zwangsabschlag bleiben wie im Vorläufer. Jede Seite und Kostenstufe wird neu simuliert.

R mischt täglich vor der Konfliktprüfung mittels std::shuffle, mt19937 mit Seeds 18210000 bis 18219999. Gleiche Seeds je Seite und Kostenstufe, libstdc++ verwenden. U priorisiert kleinere historische Rangnummern, bei Gleichstand Alphabet. G begrenzt nur die gleichzeitigen Neuzugänge der alphabetischen Auswahl auf den kleinsten regulär zugewiesenen Betrag des Tages. Freie Mittel bleiben ungenutzt. G kann so auch später den Kontostand und die Risikostufe verändern. Bei Shorts blieben die gebuchten IDs gegenüber A identisch. U tauscht später 501 von 723 Trades für nur +0,18 USDT aus.

## Dateien

b 0 früh und 1 spät, s −1 Short und 1 Long, c 1 und 2 Kostenstufe. Bei R werden Statistiken nach Berechnung pro Pfad gemittelt.

- overview.csv enthält Netto, maximalen Drawdown als Anteil, Zahl der Trades, no5, no10, both und Kontobeiträge. random.csv enthält bedingte Verteilung und Anteile. belowA ist der Anteil strikt unter dem Wert der Basis.
- attribution.csv enthält Beiträge nach BTC-Phase. Tagesqualität ist das investierte Tagesnominal mal Mittelwert sämtlicher Einzelrenditen des Tages vor Platzvergabe. Auswahl ist das Nominal mal Differenz des Mittels der Gebuchten gegen alle. Größe ist die Abweichung der tatsächlich gewichteten von gleich großen gebuchten Trades bei gleichem Tagesnominal. Rest ist der Unterschied zum gebuchten Gewinn. Bei R werden die Gleichgewichte innerhalb jedes Pfads berechnet. Lost, new und shared sind additive PnL-Beiträge entfallener, neuer und gemeinsamer Buchungen relativ zu A.
- contributions.csv zerlegt die Tagesqualität nachträglich rechnerisch in pool (Gesamtnominal mal Mittel je Signal), day_weight (Wechsel zu gleichen Tagesgewichten) und exposure (Wechsel zu tatsächlichen Tagesnominalen). Das sind keine zusätzlichen Handelstests. seat_hours misst Platzstunden, start_hours das Startnominal mal Dauer, adjusted_hours berücksichtigt Halbverkäufe. Keine tatsächliche Margin. Full wird vor Korrelation gezählt, old ist die Teilmenge bei bereits drei Altpositionen. Miss erfasst Ereignisse nach Kontostopp.
- stress.csv entfernt Extremgewinne innerhalb jeder BTC-Phase separat. Diese bereinigten Beträge sind nicht additiv. breadth.csv zeigt die zusätzlichen deskriptiven Beiträge nach allen fünf Breitenfenstern und Zuständen aus #2554. Keine Summierung über Fenster.
- sums.csv und tests.csv erlauben die unabhängige Reproduktion der Inferenz. Je Zeitraum, Richtung, Kostenstufe und Phase fünf Kontraste. Signal in Dezimalrendite pro Ereignis, Konten in USDT pro Kalenderwoche. Zweiseitig zentriert, 100.000 zirkuläre Vier-Wochen-Ziehungen pro Zeitraum mit Leerwochen, paarweise identisch. Unter zehn aktiven Wochen oder unbrauchbare Ziehungen ergeben p=1. Gemeinsame Holm-Korrektur über 160 Tests, kein Treffer bei 5 Prozent, kleinstes korrigiertes p=0,4128. Punktweise 95-Prozent-Intervalle. Keine erneute Platzvergabe innerhalb des Bootstraps.

## Reproduktion

Aus scripts/m1821 mit Python 3, NumPy und pandas. Der erste Befehl benötigt nur die veröffentlichten Wochensummen und Tests.

    OPENBLAS_NUM_THREADS=1 python stat21.py --check

Für die vollständige Reproduktion sind die lokalen historischen Dateien ../v44/{meta,series,events18.csv,account_results.csv}, ../m1811/1/ledger18.csv sowie decisions.csv aus #2554 erforderlich. Keine privaten Roharchive im Entwurf. Die Claude-Referenz b966ab0987753c621541b40553bd1253cd4b6aac aus #2557 für crosscheck.py separat auf den Python-Pfad legen.

    python phase_input.py
    g++ -O3 -march=native -ffp-contract=off -fopenmp replay.cpp -o replay
    OMP_NUM_THREADS=7 ./replay 10000
    python analysis.py
    python detail.py
    OPENBLAS_NUM_THREADS=1 python stat21.py
    PYTHONPATH=../m1821_reference python crosscheck.py

Minuten werden nur übersprungen, wenn konservative Schranken weder Spitzenwert, Drawdown noch Kontostopp verändern können. Mit ./replay 10 slow und ./replay 10 bei identischer Threadzahl stimmen paths, tape und stress mit Präfix slow bzw. trial bytegenau überein. Alle 4.258 Basisbuchungen und acht Basisaggregate stimmen. Zwei vollständige Durchläufe vor und nach Ergänzung der Phasen-Stresstabelle erzeugten identische paths.csv und tape.csv. 8/8 Claude-Tests. Referenzabgleich für 17.580 Tagesgruppen mit 12.640 Buchungen der festen Varianten sowie 160 Holm-Werte. Keine unabhängige Wiederholung der Zufallspfade oder des gesamten Marktdatenimports durch Claude.

SHA-256 der lokalen Eingaben und Ergebnisse beim dokumentierten Lauf

    32e20d8578127e24d37a4fc0e2b6f1873b4a972a13dca9d1c18a9d1ff93ea266  meta
    b7e2d9ecfda55c730de8b3a77d3e0425b11ecf2d84e185fff6e4ddb173a9643b  events18.csv
    c7077934b27606cfb10118eb0318157d7c9c11adcecdc6c77b94afe0783225c7  paths.csv
    f8b766c2c67b597d88e589366992e9e2bb940e042b72173c21cd6b350be5ba83  tape.csv
