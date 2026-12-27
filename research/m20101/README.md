# M20.101–120 · Wo der Rotation Gewinn verloren geht

**Keine Aktivierung.** Je erfolgreichem Einstieg verdient die Rotation 2026 deutlich weniger. Eine frühe Gewinnsicherung hilft im ersten Fenster etwas, kostet im zweiten aber erheblich mehr als sie rettet. Keine Variante besteht die vorab festgelegten Anforderungen.

[Prüfplan #2945](https://github.com/Achi1984/meridian/issues/2945) baut auf [#2944](https://github.com/Achi1984/meridian/pull/2944) auf. Beide Zeiträume sind Entwicklungsdaten. Keine nachträgliche Auswahl von Parametern. Datenende 30.11.2026 UTC, 2027 gesperrt. Ausschließlich historische Simulation.

## 101–110 · Unterschiede vor dem Einstieg

- [Jahresvergleich](annual.md). Für jeweils Februar bis November fallen die Gewinne des Rotationsteils bei 14 Basispunkten je Seite von 378,65 über 145,74 auf 18,72 USDT. Die durchschnittliche Gewinnerposition bringt 12,54, 8,73 und 4,16 USDT. Auch nach Normierung auf 100 USDT je Einstieg bleibt der Rückgang sichtbar. Der Anteil der modellierten Ausführungskosten am Brutto steigt trotz absolut niedrigerer Kosten von rund 15 auf 65 Prozent.
- [Vorwerte](factors.md). Die typische annualisierte 20-Tage-Volatilität der gehandelten Coins sinkt. Weder sie noch Funding oder Trendqualität trennen Gewinner von Verlierern stabil. Daraus wurden keine neuen Entscheidungsregeln abgeleitet.

## 111–115 · Wie viel Gewinn war tatsächlich zu sichern?

[Verlauf aller 430 Einstiege](mfe.md). Von 210 Verlusttrades lagen 149 vor dem endgültigen Verkauf nach modellierten Kosten im Plus. 70 erreichten mindestens 1 % des eingesetzten Nominals. Die Beobachtung eines zwischenzeitlichen Gewinns sagt noch nicht, ob er zu diesem Preis gesichert werden konnte.

Nur für die 322 Longs außerhalb von ALGO gilt im Test eine einzige Regel. Bei mindestens +1 % netto wird die Sicherung aktiviert. Fällt der modellierte Nettoerlös danach auf höchstens +0,5 %, erfolgt der Verkauf zum nächsten verfügbaren Viertelstunden-Eröffnungskurs, spätestens beim regulären Ausstieg. Keine Füllung zum Schwellenwert, keine Intrabar-Extrema und kein Nachrücken. ALGO hält seine bisherigen Ausstiegsregeln. Verglichen werden identische Einstiege. Kapitalbindung, Losgrößen und Folgepositionen werden neu berechnet.

| Nur Ausstiegsänderung, 14 bp je Seite | 2022–23 | 2024–November 2026 |
|---|---:|---:|
| Vorzeitige Verkäufe | 65 von 147 | 91 von 175 |
| Davon bessere / schlechtere Ergebnisse bei gleichem Nominal | 35 / 30 | 36 / 55 |
| Ursprünglicher Verlust wird Gewinn | 22 | 20 |
| Ursprünglicher Gewinn wird Verlust | 9 | 12 |
| Veränderung bei ursprünglichen Verlierern | +200,66 | +268,58 |
| Veränderung bei ursprünglichen Gewinnern | −170,59 | −548,96 |
| Folgewirkung geänderter Positionsgrößen | −3,70 | −5,65 |
| Gesamtänderung in USDT | +26,37 | −286,03 |

[Effekte](impact.csv) und [Einstiegsjahre](years115.csv). Im Jahr 2024 entfallen −249,14 USDT auf die Ausstiegsänderung, 2025 −33,81 und 2026 bis November −3,07. Die Jahresbeiträge beziehen sich auf das laufende Rotationsteil mit 500 USDT ohne jährlichen Neustart. Die abgeschnittenen Gewinne in 2024 sind der größte Nachteil. 2026 erreicht nur einer der 16 späteren Verlierer außerhalb von ALGO vorab die 1-%-Schwelle.

## 116–120 · Gemeinsame Kapitalsteuerung

[Alle 40 Auswertungen](scenarios.csv) für die Rotation mit 500 USDT und das Paar mit 1.000 USDT einschließlich des separaten ALGO-Kontos. Fenster 29.01.2022 bis 31.12.2023 sowie 29.01.2024 bis 30.11.2026. Netto in USDT einschließlich Funding und pauschaler Kosten von 7 bzw. 14 Basispunkten je Seite. Rückgang auf dem 15-Minuten-Raster inklusive offener Positionen. Ein früher Zeitpunkt fehlt wegen einer Kurslücke. Zwischenwerte und reale Ausführungen sind unbekannt.

| Paar mit 1.000 USDT, 14 bp | Früh netto | DD | Ohne Top 5 | Spät netto | DD | Ohne Top 5 |
|---|---:|---:|---:|---:|---:|---:|
| fixed | −84,04 | 22,40 % | −336,47 | +975,10 | 11,11 % | +369,41 |
| exit | −57,67 | 19,29 % | −320,36 | +689,07 | 16,61 % | +187,66 |
| gate_limit | +11,58 | 13,33 % | −225,31 | +750,11 | 8,64 % | +283,92 |
| defensive | +33,44 | 10,59 % | −173,43 | +732,20 | 8,74 % | +266,01 |
| defensive_exit | +56,76 | 8,45 % | −145,25 | +436,72 | 9,25 % | +95,17 |

- fixed übernimmt das unveränderte Paar. exit ändert allein die Gewinnsicherung.
- gate_limit kombiniert die bestehende M20.96-Regel für die fünf alternativen Longs mit höchstens 500 USDT gemeinsamem ALGO-Einstiegsnominal nach M20.63. Mindestens drei positive Sieben-Tage-Renditen und eine höhere Rendite des gewählten Coins als BTC sind erforderlich.
- defensive halbiert zusätzlich das jeweilige Zielnominal neuer Einstiege in beiden Teilkonten, wenn der BTC-Schluss des abgeschlossenen UTC-Vortags unter dem Durchschnitt der letzten 200 abgeschlossenen Tage liegt. Danach greift das gemeinsame Limit. Keine Zwangsverkäufe, keine Verzinsung. defensive_exit ergänzt die Gewinnsicherung.
- Ohne Top 5 entfernt je Variante die fünf besten positiven ISO-Verkaufswochen, ohne die restlichen Positionen neu zu dimensionieren. Für eine Freigabe müssen in jedem Fall der maximale Rückgang unter 15 %, Netto und Wochenstress positiv und das Netto höher als bei fixed sein. Im frühen Fenster scheitern alle am Wochenstress. Im späten Fenster bleibt die Ausgangsvariante ertragreicher.

## Gegenprüfung und Wiederholung

[Claude #2947](https://github.com/Achi1984/meridian/actions/runs/52093224652) liefert die unabhängige Ausstiegsfunktion für 322 Longs mit je zwei Kostenstufen. [Copilot #2948](https://github.com/Achi1984/meridian/pull/2948) prüft 430 BTC-Gewichte. Die Referenzen kontrollieren die Berechnung auf denselben Eingaben. Sie stellen keinen unabhängigen Markttest dar.

Python 3.11 im Ordner research/m20101 mit den Vorgängerzweigen. Folgende absolute Pfade exportieren. OLD bezeichnet die alten M19-Module, DATA den historischen Archivordner. FIXED ist fixed.csv aus #2939, ENTRIES ist entries.csv aus #2944. INPUT und BTC sind input.json und btc.csv aus #2934. Der lokale Cache ist nicht im Pull Request enthalten.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```
