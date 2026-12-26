# M19.19–28 · Drei Märkte, zwei Handelsplätze und ein gemeinsames Konto

**Keine Aktivierung.** Der interessanteste Befund betrifft ALGO. Wenn aggressive Käufer bei Binance-Perpetuals die Mehrheit stellen und am Spotmarkt höchstens die Hälfte ausmachen, bleiben im Modell bei doppelten Kosten ohne die fünf besten Wochen 29,75 USDT übrig. Bei 15 Minuten späterem Einstieg werden daraus −30,25 USDT. Die Korrektur für Mehrfachvergleiche bestätigt keinen belastbaren Vorteil.

[Prüfplan #2615](https://github.com/Achi1984/meridian/issues/2615) · [Konten](runs.csv) · [Jahre und Fenster nach ID](years.csv) · [Merkmale](conditions.csv) · [Zusatzprüfungen](sensitivity.csv)

## M19.19 · Was die letzten 60 Tage unterscheidet

[OKX](okx/README.md) lieferte lückenlose Viertelstunden für ALGO und ETH ab 01.01.2024, für ENA ab 01.10.2025, dem ersten vollständigen Monat nach Listung im September. [Binance](binance/README.md) liefert die Trend- und Kaufvolumendaten. Ende jeweils 20.12.2026 UTC. Die Auswahl der drei Coins und das starke Schlussfenster waren vorab bekannt. Frühere Daten erweitern die Stichprobe und ersetzen keinen Blindtest.

| Netto der Basisstrategie vom 22. Oktober bis 20. Dezember, USDT | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| ALGO | +339,48 | −284,21 | +578,65 |
| ETH | +96,10 | −198,86 | +124,12 |
| ENA | offen | −65,69 | +251,55 |

Die drei Märkte bewegten sich 2025 und 2026 in dieselbe Richtung, aber mit wechselndem Vorzeichen. Der Mittelwert der täglichen Schwankungsbreite aus BTC und ETH stieg 2026 von 2,40 % auf 3,22 %. Auch im schwachen Herbst 2025 war er mit 3,13 % hoch. Bei ALGO stieg der Anteil negativer Fundingraten unter den Rohsignalen 2026 von 24,34 auf 78,87 %. 2024 sank er trotz positivem Schlussfenster von 37,04 auf 11,69 %. Weder Kalender noch Volatilität oder Funding allein erklären die Gewinne verlässlich.

calendar folgt dem UTC-Kalenderjahr, prior den 305 Tagen vor last60, soweit verfügbar. 2024 fehlen die ersten zehn Tage des Vergleichsfensters. Für ENA sind 2025 nur 21 vorherige Tage verfügbar. Beiträge werden dem Einstiegszeitpunkt des durchlaufenden Kontos zugeordnet. Anders als in #2613 startet es nicht im Dezember 2025 neu. conditions.csv zählt Rohsignale einschließlich später blockierter Einstiege.

## M19.20–24 · Unveränderte Einzelregeln

Jede Zeile verwendet ein neu simuliertes Einzelkonto je Coin mit 1.000 USDT, sieben Basispunkten je Seite und individuellem Verfügbarkeitszeitraum. Alle Zahlen in USDT. Jede Regel ergänzt allein das ursprüngliche MQ11-Signal. Ergebnisse werden nicht addiert.

| Eintrittsbedingung | ALGO | ETH | ENA |
|---|---:|---:|---:|
| Basis | +321,77 | +124,43 | +196,82 |
| BTC und ETH positiv über 24 h | −159,96 | +72,17 | −338,83 |
| Marktvarianz erhöht und steigend | −13,82 | +66,06 | −402,10 |
| Dazu positive zweite Differenz | −216,88 | +65,53 | −446,59 |
| Letzte bekannte Fundingrate negativ | +434,46 | +31,88 | +377,06 |
| Dazu Erholung über 1 h | +562,17 | +31,88 | +397,04 |
| Käufermehrheit nur am Spotmarkt | +457,85 | +189,61 | +388,20 |
| Käufermehrheit nur bei Perpetuals | +731,74 | +54,19 | −44,81 |

Für negative Raten mit Erholung bleiben bei doppelten Kosten +292,08, −84,32 bzw. +227,75 USDT. Alle drei Varianten verlieren ohne die fünf besten Wochen bereits bei normalen Kosten. Die Spotmehrheit ohne Perpetual-Mehrheit übersteht doppelte Kosten in allen drei Märkten, aber ebenfalls keine Streichung der fünf besten Wochen.

Die Trendmessung vergleicht die letzten vollständig abgeschlossenen Binance-Perpetual-Kerzen mit den Schlusskursen vor 96 Intervallen. Die Varianz ist der Mittelwert der Summen quadrierter 15-Minuten-Logrenditen von BTC und ETH über 24 Stunden. rv erfordert einen Wert über dem vorherigen Siebentagesmittel und über dem Vortag. accel prüft zusätzlich die zweite Tagesdifferenz. Fehlender Vorlauf erfüllt die Regel nicht. Die zuletzt vor Einstieg verfügbare OKX-Rate wird mit null verglichen. Eine Erholung bedeutet eine positive letzte Stunde. Die Kaufquote ist das aggressive Kaufvolumen geteilt durch das Gesamtvolumen der letzten abgeschlossenen Viertelstunde. Für gegenläufige Regeln müssen beide Volumina positiv sein. Mehrheit bedeutet strikt mehr als 50 %.

### M19.23 · Preisrichtung nach einem Volumenschub

[132 auswertbare Vergleiche mit Tageskontrolle](lead/README.md). In 33 von 36 Gesamtauswertungen folgten stärkere absolute Bewegungen. Keine der 36 Richtungsprognosen hielt der Korrektur stand. Der einzelne ENA-Befund von Ende 2025 wiederholte sich 2026 nicht. Die mittleren gerichteten Bruttobewegungen reichten von −6,24 bis +3,70 Basispunkten, bei modellierten Kosten von rund 14 Basispunkten für beide Seiten.

### M19.24 · ALGO mit Kaufmehrheit nur bei Perpetuals

| Buchungen über 2024–2026 | Regulär | Doppelte Kosten |
|---|---:|---:|
| Netto bei 81 Abschlüssen | +731,74 | +617,00 |
| Maximaler Rückgang | 9,83 % | 10,23 % |
| Ohne drei größte Gewinne | +404,06 | +293,74 |
| Ohne fünf beste Wochen | +124,45 | +29,75 |
| Einstieg 15 min später | +556,32 | +441,54 |
| Später und ohne fünf beste Wochen | +64,67 | −30,25 |

2024 und 2025 trugen +302,05 und +356,61 bei, 2026 bis zum 20. Dezember nur noch +73,08. Im jüngsten Kalenderjahr reichen schon die drei besten Trades, um das Vorzeichen zu wechseln. Die Variante entstand aus einer größeren Auswahl. Die ergänzende Auswertung verschiebt alle Ein- und Ausstiege der Einzelregeln um ein Intervall mit Neuberechnung der Konten. Zusätzlich wurden 20.000 zirkuläre 28-Tage-Blockstichproben auf täglichen Nettobeiträgen nach Einstieg einschließlich Leer- und Verlusttagen gerechnet. Zweiseitiger zentrierter Test gegen null bzw. gegen die jeweilige Basis. Holm jeweils über 66 Zeilen, inklusive Kontrollzeilen mit p=1 im Paarvergleich. Keine Regel besteht bei 5 %. Diese nachträgliche Prüfung dient der Diagnose. Die Stichproben bilden Kontopfade nicht neu auf.

## M19.25–28 · Kapitalgrenzen, Ausstiege und freie Reserve

Das gemeinsame Konto beginnt 2024 mit ALGO und ETH. ENA kommt im Oktober 2025 hinzu. Tabelle für vier Stunden Haltedauer ohne Mindestreserve. Alle Positionen sind Long. Angegeben ist die Obergrenze je Coin bezogen auf das Startkapital.

| Anteil | Netto USDT | Maximaler Rückgang | Doppelte Kosten | Ohne fünf beste Wochen |
|---|---:|---:|---:|---:|
| 5 % | +44,41 | 8,20 % | −36,80 | −51,07 |
| 10 % | +88,83 | 15,49 % | −73,61 | −102,14 |
| 15 % | +133,24 | 22,00 % | −110,41 | −153,21 |
| 25 % | +222,07 | 33,16 % | −178,49 | −255,35 |
| 50 % | +426,54 | 52,28 % | −317,95 | −442,90 |

Bei 5–25 % blieb die Effizienz bei normalen Kosten mit 0,192 USDT je 1.000 gebundenen USDT-Stunden gleich. Der dynamische Ausstieg fiel bei 5 % auf 0,146. Er schnitt in allen 40 paarweisen Portfoliovergleichen schlechter ab. Dabei wird nach mindestens 2 % Schlussgewinn und einem Rückgang von mindestens 1 % vom besten Schluss zusätzlich unterdurchschnittliches Volumen (unter dem Median der vorigen 96 Kerzen) oder ein negativer Stundentrend verlangt. Ausstieg am nächsten Open, spätestens nach 16 Kerzen.

Bei 50 % und fixer Frist senkte eine Reserve von 250 USDT den Rückgang von 52,28 auf 46,72 %, aber auch den Nettogewinn von 426,54 auf 407,67 USDT. Bei doppelten Kosten verschlechterte sich der Verlust von 317,95 auf 407,65 USDT. In der zusätzlichen Kontrollrechnung mit gemeinsamem Neustart zum 01.10.2025 (common_start) blieben bei 5 % mit fixer Frist +12,37 USDT und bei doppelten Kosten −36,95 USDT. Kein gemeinsames Konto blieb bei doppelten Kosten positiv.

## Rechenregeln und unabhängige Prüfung

[MQ11-Basis](../m192/README.md). Käufe zum nächsten Open, Verkäufe vor gleichzeitigen Käufen. Ein Platz je Coin. Realisiertes Guthaben abzüglich gebundener Einstiegsnominale, gezahlter Gebühren, aufgelaufener Fundingkosten und optional 250 USDT wird gleichmäßig auf zeitgleiche freie Signale verteilt, höchstens bis zur jeweiligen Grenze. Kein zusätzlicher Gebührenpuffer für neue Einstiege. Die Reserve ist eine Eintrittsregel und keine Verlustgarantie. Nettogewinn je 1.000 USDT-Stunden ist 1.000 mal der Nettogewinn geteilt durch die Summe aus Einstiegsnominal mal Haltedauer in Stunden. Überlappungen zählen separat.

Gebühren und Slippage zusammen 7 oder 14 Basispunkte je Seite. Funding zum Open angenähert, Eintritt exklusiv und Austritt inklusiv. Frühe Zeitstempel bis sieben Sekunden abweichend auf den planmäßigen Termin gelegt. Drawdown auf Basis von Viertelstunden-Opens, keine Intrabar-Tiefs. Positive Spitzenergebnisse nachträglich ohne Neubelegung entfernt, je Trade bzw. ISO-Einstiegswoche. Börsenübergreifende Datenverfügbarkeit am nächsten Open, Mengen und Ausführung sind modelliert. Keine Live-Freigabe.

[Claude #2617](https://github.com/Achi1984/meridian/issues/2617) lieferte die Ausstiegsreferenz im Artefakt 17924123374. 1.766 Rohsignale und alle gebuchten Ausstiege stimmen mit den jeweiligen Regeln überein. 84.737 Buchungen aus 146 Pfaden einschließlich Wiederholungen wurden gegen #2609 abgeglichen. Die Kontosummen und Kapitalstunden stimmen. Keine unabhängige Neubeschaffung der Rohdaten oder komplette Fremdsimulation der Kapitalvergabe. Copilot-Zuweisung #2616 mit HTTP 403 abgelehnt, Kapitalstundentest lokal übernommen.

## Reproduktion vor 2027 in Wien

Python 3.12, NumPy und curl. Daten wie in [OKX](okx/README.md) und [Binance](binance/README.md) erzeugen. [Prüfsummen](inputs.json) werden vor den Läufen kontrolliert. Beide Referenzen separat unter /tmp/ref/scripts bereitstellen. Aufruf aus scripts/m193.

```sh
python experiment.py /tmp/m193 /tmp/m193out
python sensitivity.py /tmp/m193 /tmp/m193out
PYTHONPATH=/tmp/ref python validate.py /tmp/m193 /tmp/m193out
python -B -m unittest -q
(cd lead && python -B -m unittest -q && python shocks.py /tmp/m193)
(cd binance && python -B -m unittest -q)
```
