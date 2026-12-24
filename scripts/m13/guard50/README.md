# Meridian M13.46–50 · Tag-7-Short

**Entscheidung vom 24.12.2026**  
Keine Paperfreigabe. Der Funding-Schutz erzielte im Standardlauf das höchste Nettoergebnis. Sein direkter Mehrwert hing fast vollständig von fünf Wochen ab. Die Kombination hatte den kleinsten maximalen Rückgang. Keine der drei neuen Regeln bestand die statistische Prüfung.

[Vorabplan #2372](https://github.com/Achi1984/meridian/issues/2372) auf c86852d aus #2371. Historische Binance-Kontrakte vom 01.12.2021 bis 30.11.2026 UTC. 2027 ist gesperrt. Keine Order, Betriebsänderung oder automatische Übernahme.

## M13.46 bis M13.48 · Vergleich

Je 1.000 USDT Startkapital. Nettoergebnisse in USDT über den gesamten Zeitraum. Alle fünf Varianten bearbeiten dieselben 185 vollständigen Pfade aus #2366. Die zwei Kontrollen reproduzieren die Ergebnisse von #2369 mit beiden Kostensätzen.

| Regel | Trades | Netto | Max. Rückgang | Schlechtester Trade | Über Plan | Mehrverlust über Plan | Doppelter Kostensatz ohne fünf beste Wochen |
|---|---:|---:|---:|---:|---:|---:|---:|
| Basis | 138 | 250,76 | 5,50 % | −12,80 | 36 | 24,58 | 52,85 |
| Squeeze-Halbierung | 138 | 223,07 | 3,44 % | −9,48 | 19 | 10,16 | 59,53 |
| Tiefenlimit | 128 | 234,51 | 5,50 % | −12,46 | 35 | 23,83 | 43,19 |
| Funding-Halbierung | 138 | 283,19 | 4,90 % | −12,92 | 29 | 14,46 | 81,32 |
| Kombination | 128 | 209,79 | 3,28 % | −6,73 | 15 | 3,99 | 54,82 |

**Tiefenlimit.** Höchstens 1 % des kleineren Buchvolumens innerhalb ±1 % beim letzten verfügbaren Snapshot des Vortags. Der Test blockiert bei fehlender Tiefe oder unter 5 USDT zulässigem Nominal. Acht fehlende Beobachtungen kosteten gegenüber der Basis 27,56 USDT. Für KGEN und APR lag die erlaubte Größe unter 5 USDT. Ihre ausgelassenen Verluste ersparten 12,15 USDT. Kleinere Positionen in INIT und LYN verbesserten das Ergebnis bei sonst festen Basisgrößen um 5,17 USDT. Veränderte spätere Größen kosteten 6,01 USDT. Die zwei tatsächlich messbaren Ablehnungen reichen für eine Bewertung der Filterwirkung kaum aus. Die Daten belegen weder Ausführbarkeit am Folgeopen noch heutige OKX-Liquidität.

**Funding.** Erreichen die seit Einstieg gebuchten Nettozahlungen an den Short −0,5 % des Anfangsnominals oder weniger, wird einmalig die Hälfte eine Minute später geschlossen. Die bisherigen Zahlungen bleiben vollständig erhalten. Bei festen Basisgrößen half das in 12 von 16 Fällen. Von +32,43 USDT Gesamtunterschied entfallen +17,73 auf die Eingriffe einschließlich +10,79 Funding und +14,69 auf die nachfolgenden Größenänderungen. Die Einzelwerte sind gerundet.

**Wie stabil ist der Mehrwert?** Nachträgliche Diagnose im Standardlauf aus attribution.csv. Zieht man die fünf besten Einstiegswochen der direkten Differenz bei identischen Größen ab, bleiben +0,13 USDT. Ohne die fünf besten Einzelfälle sind es −1,66 USDT. Diese Frage unterscheidet sich vom Stresstest des ganzen Kontos in der letzten Tabellenspalte. Dort werden fünf Wochen des absoluten Nettoergebnisses im teureren Lauf entfernt. Keine dieser Rechnungen simuliert die Kontogröße nach dem Entfernen neu.

**Kombination.** Tiefenlimit und erste ausführbare Halbierung, davon 69 wegen Squeeze und 11 wegen Funding. Bei Gleichstand zählt Funding. Der ursprüngliche Stopp und das reguläre Ende haben Vorrang. Keine zweite Halbierung, kein Wiederaufbau. Gegenüber der Basis sinkt die Summe der Verluste oberhalb des geplanten Budgets um 20,59 USDT, das Nettoergebnis um 40,97 USDT.

## M13.49 · Was passiert bei schlechter Ausführung?

Alle vier Spalten verwenden 20 Basispunkte je Seite. Jede Zelle ist das kumulierte Netto in USDT nach erneuter Simulation einschließlich Risikolimits.

| Regel | Doppelte Kosten | Stopp 5 Minuten später | 5 % schlechterer Stopp | Verzögerung und 20 % schlechter |
|---|---:|---:|---:|---:|
| Basis | 229,33 | 176,67 | 63,77 | −129,28 |
| Squeeze | 202,46 | 189,65 | 35,89 | −131,84 |
| Tiefenlimit | 214,68 | 178,22 | 57,89 | −137,86 |
| Funding | 260,46 | 224,03 | 85,73 | −127,27 |
| Kombination | 190,75 | 180,33 | 64,81 | −127,32 |

Bei Verzögerung gilt der schlechtere Wert aus Modellfill und Open fünf Minuten später, begrenzt auf 120 Stunden. Funding läuft weiter, neue Halbierungen nach dem ursprünglichen Stoppsignal sind gesperrt. Die Preisaufschläge treffen jeden Stopp. Dies sind hypothetische Belastungen ohne geschätzte Eintrittswahrscheinlichkeit. Im Extremfall griff bei vier Konten die 15-%-Sperre. Die Kombination blieb bei 13,52 % maximalem Rückgang und erlitt ebenfalls einen Verlust. Im 5-%-Szenario sind alle fünf Ergebnisse ohne die stärksten fünf Wochen negativ.

## M13.50 · Gegenprüfung

Einseitige Wochenprüfung mit 262 Wochen, zirkulären Vierwochenblöcken, 20.000 zentrierten Ziehungen und Seed 1332. 95 alte plus drei neue Vergleiche. Tiefenlimit, Funding und Kombination erreichen t-Werte von 2,26 / 2,52 / 2,49 und Holm-Werte von 0,801 / 0,403 / 0,552. Erforderlich sind t über 3 und sowohl Holm als auch Bonferroni höchstens 0,05. Außerdem gelten die bisherigen Kriterien aus #2366. Die Historie wurde schon zur Ideenfindung genutzt. Die Zusatzszenarien dienen allein der Belastungsanalyse.

Claude lieferte über [#2373](https://github.com/Achi1984/meridian/issues/2373) unabhängige Funktionen für Größenlimit und Auslöser. Die Codex-Gegenrechnung liest die Rohdaten und prüft 3.244 Abschlüsse aus 25 Läufen einschließlich sieben erzwungener Ausstiege. Sie übernimmt die Kontobelegung, die ursprüngliche Größe und den Sperrzeitpunkt. Keine unabhängige Replikation der gesamten Kontosteuerung.

### Wiederholung

Python ab 3.10, NumPy und pandas. Eingaben aus ../seven/README.md im dort dokumentierten Verzeichnis und family.csv sowie results.csv aus ../half. Im Verzeichnis guard50 ausführen.

    python -m unittest
    python -m unittest discover -s independent50
    python run50.py
    cat fills.part* | cmp - fills.csv
    python audit.py
    python attribution.py

results.csv enthält 25 Kontoläufe. Die statistischen Spalten gelten für die drei neuen Standardläufe. family.csv enthält die 98 Vergleiche. Die sortierten Teile fills.part00 bis fills.part13 enthalten das vollständige simulierte Journal.
