# M19.29–38 · ALGO-Kaufdruck im längeren Rückblick

**Den Long-Filter weiter beobachten. Keine Aktivierung.** Der Kaufdruckfilter reduziert die Verluste in der älteren Stichprobe deutlich. Er erzielt dort selbst keinen Gewinn. Fünf starke Wochen entscheiden über das Vorzeichen der gesamten Nettorechnung seit Februar 2022. Das gespiegelte Short-Modell und das gemeinsame Konto verlieren.

[Vorabplan #2620](https://github.com/Achi1984/meridian/issues/2620) · [Konten](runs.csv) · [Jahresbeiträge](years.csv) · [Kontrollen](controls.csv)

## M19.29 · Wie weit der Test zurückreicht

209.280 [OKX-Viertelstunden](okx/README.md) ab 01.01.2021 bis 20.12.2026 UTC. Der Zeitraum mit durchgehend belegten Fundingterminen beginnt am 26.02.2022. Pro Pfad 1.000 USDT Startkapital. Einfache und doppelte Kosten sind 7 und 14 Basispunkte je Seite inklusive modellierter Slippage. Alle Gewinne und Verluste in USDT.

| Modell und Zeitraum | Abschlüsse | Netto | Max. Rückgang | Doppelte Kosten | Ohne fünf beste Wochen bei einfachen Kosten |
|---|---:|---:|---:|---:|---:|
| Ungefiltert 26.02.22–20.12.26 | 796 | −630,90 | 82,62 % | −879,21 | −1.005,74 |
| Long-Filter 26.02.22–20.12.26 | 115 | +572,07 | 20,60 % | +406,24 | −16,67 |
| Long-Filter 26.02.22–31.12.23 | 34 | −137,81 | 20,60 % | −179,40 | −247,65 |
| Long-Filter 01.01.24–20.12.26 | 81 | +731,74 | 9,83 % | +617,00 | +124,45 |

Die beiden Teilzeiträume starten separat. Die Neukalkulation ab 2024 reproduziert #2619. Unterschiedliche Kontostände verändern die Positionsgrößen und verhindern Addition. Von 115 Abschlüssen sind 67 positiv. Im Gesamtpfad verbleiben ohne drei beste Trades +252,37. Bei doppelten Kosten ohne die fünf besten Wochen sind es −149,16. Die Stressabzüge entfernen positive Beiträge aus dem bestehenden Pfad ohne Neubelegung.

**2021 hat eine andere Beleglage.** 32 Long-Abschlüsse ergeben nach modellierten Handelskosten vor sämtlichem Funding +112,03. Für 15 betroffene Abrechnungen fehlen Raten. Der Ausstieg am 23.02.2021 um 14:45 UTC liegt in einer umsatzlosen Viertelstunde. Wird das Geschäft nachträglich ausgeschlossen und die Kontogröße neu berechnet, bleiben +42,24 vor Funding. Das ist eine Ausführbarkeitsdiagnose, keine handelbare Regel. In der Spalte missing zählen betroffene Trades, in den [Szenarien](hypothetical.csv) zählen einzelne Abrechnungen.

Für die ergänzenden Szenarien bleiben bekannte Raten erhalten. Für jede fehlende Rate werden einheitlich −10, 0 oder +10 Basispunkte angenommen. Die zusammenhängende Rechnung 2021–23 ergibt jeweils −4,59, −21,00 oder −37,78 bei einfachen Kosten. Diese Annahmen sind keine historischen Daten und keine garantierten Grenzen. Im Feld net der exFunding-Zeilen ist Funding vollständig ausgeklammert.

## M19.30–32 · Übertragbarkeit, Open Interest und Liquidationen

- [Marktvergleich](cross/README.md). Vom 22.10. bis 20.12.2026 waren 41 der 47 Märkte beidseitig abgedeckt. Nach Ausschluss von ALGO und BTC blieben 39 Vergleichsmärkte, davon 32 durchgehend über der zusätzlichen Umsatzschwelle. 17 Konten waren positiv, zwei ohne die drei größten Beiträge, keines ohne die fünf besten Wochen. Der Filter reduzierte die Zahl der Modellgeschäfte von 1.266 auf 201. Bei nur 60 Tagen ist der Wochenstress besonders streng. Die Kontrollmärkte haben keine mehrjährige Bestätigung.
- [Open Interest und Funding](context/README.md). Die 68 Einstiege nach steigendem und 47 nach fallendem OI brachten im Mittel +4,97 und +4,98. Beide Gruppen verloren bis 2023. Alle vier Kombinationen aus OI-Richtung und Funding-Vorzeichen verloren nach Entfernung ihrer jeweiligen drei größten Gewinne. Gruppierte Beiträge auf bestehenden Pfaden, keine neu simulierten Konten. OI allein identifiziert keine Positionseröffnungsrichtung.
- Liquidationsmeldungen lagen nur für vier vorhergehende Stunden vor. Für 111 Einstiege bleibt der Wert unbekannt. Die Stichprobe erlaubt keine Freigabe und keinen belastbaren Vergleich.

## M19.33 · Warum 2026 schwächer ist

[Zerlegung](attribution.csv), jeweils volle Kontohistorie und Eintrittsjahr in UTC.

| Jahr | Gewinner / Trades | Ø Gewinn | Ø Verlust | Netto | Ohne drei beste Trades des Jahres |
|---|---:|---:|---:|---:|---:|
| 2022 ab 26.02. | 12 / 26 | 20,38 | −24,53 | −98,83 | −220,91 |
| 2023 | 3 / 8 | 13,50 | −15,90 | −38,98 | −79,48 |
| 2024 | 15 / 25 | 34,81 | −24,20 | +280,19 | +46,29 |
| 2025 | 20 / 30 | 29,21 | −22,76 | +356,61 | +38,97 |
| 2026 bis 20.12. | 17 / 26 | 11,64 | −13,86 | +73,08 | −12,46 |

Die Trefferquote veränderte sich von 66,7 auf 65,4 %. Die drei größten Gewinner trugen 2025 zusammen +317,64 und 2026 nur +85,54 bei. Auch der Median eines Trades fiel von +8,83 auf +4,95. Kleinere Gewinnbeträge und vier Abschlüsse weniger erklären die Ergebnisänderung rechnerisch. Eine kausale Marktursache ist offen.

## M19.34–37 · Zeitfenster, Short, Ausführung und Kombination

[Kaufquotenfenster](windows.csv) · [Abdeckung](availability.csv) · [Verzögerungen](latency.csv) · [Orderbuch](depth.csv)

| Kaufquote vor MQ11-Einstieg | Trades | Netto | Max. Rückgang | Doppelte Kosten | Ohne fünf beste Wochen |
|---|---:|---:|---:|---:|---:|
| 1 Minute | 180 | +411,48 | 47,51 % | +117,77 | −360,09 |
| 5 Minuten | 158 | +278,38 | 23,28 % | +33,71 | −361,63 |
| 15 Minuten | 115 | +572,07 | 20,60 % | +406,24 | −16,67 |
| 30 Minuten | 136 | −67,75 | 38,91 % | −237,19 | −564,15 |
| 60 Minuten | 149 | +390,40 | 33,33 % | +144,62 | −340,98 |

Ein ergänzender [Blocktest](bootstrap.csv) verglich die mittleren täglichen Nettobeiträge mit null, einschließlich Leertagen. 20.000 zirkuläre Stichproben mit 28-Tage-Blöcken, zweiseitig zentriert, Startwert 2620, Holm über zehn Vergleiche. Kein Befund bei 5 %. Die Statistik resampelt Tagesbeiträge, berechnet keine neuen Kontopfade. Das 15-Minuten-Fenster war bereits in früheren Versuchen ausgewählt worden.

Gespiegelte Shorts verlieren bei 196 Abschlüssen 683,83 USDT. Bei gemeinsamer Platzbelegung bleiben 306 Abschlüsse und −240,50 USDT. Über die 15-Minuten-Regel entstehen bei doppelten Kosten −760,70 und −507,41. Die Finanzierung nutzt nominelle Termine. Sechs Short-Grenzen treffen auf gerundete frühere Fundingzeiten, siehe OKX-Prüfung.

| Einstieg später, Haltedauer jeweils 240 Minuten | Netto | Rückgang | Doppelte Kosten | Doppelt ohne fünf beste Wochen |
|---|---:|---:|---:|---:|
| 0 min | +572,07 | 20,60 % | +406,24 | −149,16 |
| 1 min | +604,21 | 18,68 % | +438,91 | −87,44 |
| 5 min | +624,76 | 15,35 % | +457,95 | −69,24 |
| 15 min | +546,60 | 18,21 % | +377,13 | −102,37 |

Alle 123 relevanten Rohsignalfenster wurden mit den OKX-Minutenkursen abgeglichen. Der Rückgang wird auf den Viertelstunden-Opens plus Einstieg und Ausstieg gemessen. Die beste Verzögerung ist eine Beobachtung innerhalb der untersuchten Daten. 23 getrennte OKX-Orderbuchproben am 26.12.2026 ergaben einen Median von 0,92 Basispunkten für den besten Spread und 7,22 Basispunkten für den sofortigen Kauf und Verkauf von rund 1.000 USDT über mehrere Preisstufen vor Gebühren. Eine Anfrage lief in ein Zeitlimit. Die Proben stammen aus rund vier Minuten nach dem Untersuchungszeitraum. Historische Geld- und Briefkurse sowie realisierte Ausführungen sind nicht belegt. Die Proben wurden nicht rückwirkend in die Rendite eingerechnet.

## M19.38 · Abnahme und Testregeln

[Claude #2622](https://github.com/Achi1984/meridian/issues/2622) · [Referenzabgleich](reference.csv). 3.740 Modellbuchungen einschließlich überlappender Zeiträume und Kostenstufen. Die unveränderte Referenz stimmt bei sämtlichen Einstiegszeiten, Ausstiegszeiten und Richtungen überein. Claude berechnete beide Gebühren auf das Einstiegsnominal. Das ergab für Long +572,57 statt +572,07. Nach Angleichung auf den jeweiligen Ausstiegswert in einer separaten Speicherkopie stimmten alle Beträge bis auf Rundung überein. Die Referenz prüft den 15-Minuten-Kern, weder die unabhängige Beschaffung noch alle Zusatzstudien. Copilot-Zuweisung #2621 scheiterte mit HTTP 403. Die Latenztests wurden lokal übernommen.

MQ11 Long verwendet die letzte abgeschlossene OKX-Kerze vor Einstieg. Hoch mindestens 102 % des Opens vier Kerzen vor Einstieg, rote Kerze mit Schluss höchstens 99,5 % des Hochs, Volumen mindestens 1,5-mal Median der 96 vorherigen Kerzen. Auf Binance beträgt der Anteil aggressiver Käufer bei Perpetuals mehr als 50 %, am Spotmarkt höchstens 50 %. Short spiegelt den Preis auf ein Tief von höchstens 98 %, grüne Kerze mit Schluss mindestens 100,5 % des Tiefs, Kaufanteile unter 50 % bzw. mindestens 50 %. Fehlendes oder unbrauchbares Volumen schließt das Fenster aus. 70 fehlende Spot-Viertelstunden und 1.073 fehlende Spot-Minuten im Binance-Archiv wurden für die Kaufdruckmessung gesperrt. Ebenso ausgeschlossen sind unvollständige Schlusszeitstempel und Nullvolumen. Kein Auffüllen mit Preisen anderer Börsen.

Einstieg zum folgenden Open nach mindestens 100 Kerzen Vorlauf, ein Platz, Nominal höchstens 1.000 USDT bzw. verfügbares Guthaben vor Gebühr. Verkauf oder Rückkauf 16 Viertelstunden später, erneuter Einstieg gleichzeitig zulässig. Keine Margin- oder Liquidationssimulation. Funding am Open angenähert, Eintritt exklusiv und Austritt inklusiv. Beiträge nach Einstiegswoche in UTC. Keine Live-Änderungen.

## Reproduktion vor 01.01.2027 in Wien

Python 3.12, NumPy und curl. Historische Daten nach [OKX-Anleitung](okx/README.md) ergänzen. Für die Referenz das Verzeichnis scripts/m194_reference auf dem Python-Suchpfad unter /tmp/ref bereitstellen. Aufruf aus scripts/m194. Die separaten Prüfungen haben Anleitungen in den jeweiligen Unterordnern.

```sh
python binance.py /tmp/m194
python okx/download.py /tmp/m194 /tmp/m193
python minutes.py /tmp/m194
python check_inputs.py /tmp/m194
python algo.py /tmp/m194 /tmp/m194out
python stress.py /tmp/m194 /tmp/m194out
python robustness.py /tmp/m194 /tmp/m194out
python funding_sensitivity.py /tmp/m194 /tmp/m194out
PYTHONPATH=/tmp/ref python verify.py /tmp/m194 /tmp/m194out
python -B -m unittest -q
```
