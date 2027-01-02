# TS51–60 · Was nach Kosten und wenigen Glückstreffern bleibt

[Auftrag und Prüfregeln #3272](https://github.com/Achi1984/meridian/issues/3272) · 31.12.2026 · ausschließlich lesende Nachprüfung. **Kein Kandidat erfüllt alle Voraussetzungen für eine neue Freigabe.**

## TS51–54 · Paperkonten

Abgeschlossene Modelltrades in USDT. Kontostände ALGO am 31.12. um 06:45 UTC, WLD um 06:47 UTC. Je 1.000 USDT Startkapital. Die Nominale unterscheiden sich. WLD setzt nur 100 USDT je Einstieg ein. Die Summen sind keine gemeinsame Renditerangliste.

| Modell | Abschlüsse | Netto | Doppelte Ausführung | Ohne drei beste | Beides | Ohne besten UTC-Ausstiegstag |
|---|---:|---:|---:|---:|---:|---:|
| ALGO 120 | 9 | 68,42 | 55,76 | 8,70 | 0,29 | 41,73 |
| ALGO 240 | 8 | 41,70 | 30,46 | −23,38 | −30,37 | 12,28 |
| WLD Basis | 22 | 6,50 | 0,77 | −10,88 | −15,83 | −2,88 |

Alle acht Einstiege von ALGO 240 finden sich bei ALGO 120 wieder. Die 17 Abschlüsse beruhen auf neun verschiedenen Einstiegszeitpunkten. Beide Konten haben dieselben sechs Ausstiegstage. Auf den acht gemeinsamen Einstiegen lag 120 fünfmal vorn. Der Vorteil von 28,49 USDT sinkt ohne die größte positive Paardifferenz auf 4,74 USDT. Das ist eine ergänzende Konzentrationsdiagnose. Keine unabhängigen Wiederholungen und keine nachträgliche Wahl der Haltedauer.

Bei WLD stehen zusätzlich −0,73 USDT aus einer offenen Position im eingefrorenen Stand. Zusammen +5,76 USDT. Alle 22 abgeschlossenen Modelleinstiege liegen vor dem protokollierten Signalempfang, im Median 14,04 Minuten. Das Signal kann auf bereits abgeschlossenen Kerzen beruhen. Der modellierte Open war zum Empfang trotzdem vorbei. Der Gewinn zu damals verfügbaren Geld- und Briefkursen ist unbekannt. Die offene Position ist im Stressvergleich ausgeschlossen.

## TS55 · RE134 gegen feste ETF-Ziele

[RE131–140 #2898](https://github.com/Achi1984/meridian/pull/2898), 1.000 USD, gleiche Zeitfenster und Kostenstufen. Zwei Fenster, zwei Kostenstufen und zwei Ausführungsverzögerungen ergeben acht miteinander verwandte Fälle. Basisfall 2020 bis November 2026 bei erster Eröffnung.

| Strategie | Jahresrendite nach Kosten | Max. Rückgang | Calmar |
|---|---:|---:|---:|
| RE134 | 9,59 % | 10,02 % | 0,958 |
| RE81, jährlich auf je ein Drittel SPY/QQQ/GLD | 15,91 % | 23,08 % | 0,689 |
| Einmal gleichgewichtet halten | 15,20 % | 24,97 % | 0,609 |

RE134 hat in allen acht Fällen gegenüber beiden Kontrollen weniger Rückgang, höheren Calmar und weniger Rendite. Im schlechtesten Fall bleiben ohne die fünf besten Wochen 322,29 USD Modellgewinn. Die größte Einbuße beträgt 10,13 %. Die Mindestjahresrendite von 12 % wird in keinem Fall erreicht. RE134 verwendet variable ETF-Quoten, Cash und ein BTC-Teilbudget. Der Vergleich mit den voll investierten Kontrollen isoliert den Nutzen des Timings bei gleichem Risiko nicht. Kein zusätzlicher rückwirkend optimierter Vergleich.

## TS56 · Momentum

- Der Momentum-Ausstieg auf den acht ALGO-240-Einstiegen summiert sich auf +86,11 USDT. Ohne die drei größten Gewinne bleiben −2,90 USDT, bei zusätzlicher Kostenverdopplung −9,90. Die Alternativen in report.json haben kein eigenes Konto. Frei werdende Plätze werden nicht neu belegt.
- [R42](../R42-MOMENTUM-CARRY-AUDIT-2026-09-14.md) berichtet 22 abgeschlossene historische Körbe, 16 verworfene Termine und −432,06 USD netto. Quellenbefund ohne neue Marktberechnung.
- [TS41](https://github.com/Achi1984/meridian/pull/3260) und [TS42–50](https://github.com/Achi1984/meridian/pull/3271) über 53 Wochen. Aus 1.000 USD werden bei mittlerer modellierter Zwangsabrechnung 1.637,80 USD für Residual und 1.183,31 USD für Rohmomentum. Ohne die besten fünf Wochen 630,96 und 478,94 USD. 48 Rangwechsel in 70 überlappenden Teilungen. 1.082 von 10.000 zufälligen Richtungsverteilungen erreichen mindestens den Residual-Endwert. Keine projektweite Überoptimierungswahrscheinlichkeit.

## TS57–58 · Robustheit und Grenzen

Die Paperrechnung verdoppelt Gebühren samt modellierter Slippage bei unveränderten Positionen. Funding bleibt einmal mit Vorzeichen enthalten. Pro Stressstufe werden die drei größten positiven Abschlüsse dieser Stufe abgezogen. Mangels fünf vollständiger Wochen ist der Wochentest für diese Konten offen. Drei Trades ersetzen ihn nicht. Auf den historischen TS41-Reihen gilt die dortige Stressdefinition einschließlich belastenden Fundings.

[MQ09 #2601](https://github.com/Achi1984/meridian/pull/2601) untersucht zwei kurze OKX-Abschnitte mit derselben V12.67-Einstiegsregel. Doppelte Kosten ohne drei beste Trades ergeben für 120 Minuten −0,26 und +29,76 USDT, für 240 Minuten +36,06 und +74,88 USDT. Die historische 120-Minuten-Zelle ist keine Gleichsetzung mit dem V12.61-Paperkonto. Die 365-Tage-Binance-Reihe V12.155 bis Ende November 2026 verliert schon regulär 310,31 USDT.

[MQ11–15 #2605](https://github.com/Achi1984/meridian/pull/2605) vergleicht dasselbe kurze Fenster Oktober bis Dezember 2026. Bei doppelten Kosten ohne die drei besten Trades bleiben für ALGO 240 auf OKX +224,71 USDT, auf Binance −96,96 USDT. Die Auswahl der Einstiege unterscheidet sich. Die Studien überlappen und dürfen nicht addiert werden.

## TS59–60 · Gegenprüfung und Entscheidung

[Claude #3274](https://github.com/Achi1984/meridian/issues/3274), Lauf 52919998666. Die 39 Eingaben waren bytegleich, alle zwölf Referenzwerte zu Netto, doppelten Kosten und beiden Ausschlussprüfungen stimmen innerhalb 1e−10. Sechs Referenztests bestanden. [Copilot #3275](https://github.com/Achi1984/meridian/pull/3275) prüft Quellen und Abgrenzung separat.

ALGO 120 hat Priorität für weitere Beobachtung, wegen geringer Stichprobe und sehr kleinem Restpuffer ohne Freigabe. ALGO 240 bleibt ein abhängiger Vergleich. WLD braucht ausführbare Kurse nach Signalempfang. RE134 dient als defensive Referenz. Die Momentum-Varianten liefern keinen robusten Vorsprung. Keine Änderung an Paperbots, M19.183 oder iOS.

### Reproduktion

Im Verzeichnis mit Python 3.11 oder neuer `python -m unittest -v` und `python audit51.py` ausführen. Die Ausgabe entspricht report.json. SHA256SUMS schützt die Eingabeschnappschüsse. data/sources.json enthält die Commitstände. exits.csv stammt aus #3241, die ALGO-Einstiegslisten aus #3251. events.json enthält die zugehörigen ALGO-Ausstiege aus den Git-Ständen in snap.json. Dort liegen auch die WLD-Zeitstempel aus wld-breakout-forward.json. periods.csv und annual.json stammen aus #2601, venues.csv aus #2605, scores.csv aus #2898, weeks.csv, ranking.csv und diagnostics.json aus #3271. Die Auswertung validiert die historischen Tabellen und berechnet die angegebenen Paper- und Momentumwerte neu. Sie rekonstruiert keine fehlenden Marktdaten.
