# Meridian M13.66–70 · Positionsgrößen und Ausführung

24.12.2026 · [Vorabplan #2384](https://github.com/Achi1984/meridian/issues/2384) · [Claude-Referenz #2385](https://github.com/Achi1984/meridian/issues/2385) · [Grundlage #2383](https://github.com/Achi1984/meridian/pull/2383)

**Keine Freigabe.** Bei gleicher Datenabdeckung bleibt die Kombination auf OKX 4,76 USDT hinter dem bisherigen Funding-Schutz. Sie begrenzt den maximalen Rückgang und hält dem Kostenstress besser stand. Auf Binance sinken Ertrag und Stressergebnis deutlich. Bei mehreren Rückkäufen bleibt die Liquidität fraglich.

## M13.66 und M13.67 · Historischer Vergleich

Tag-7-Short ab 00 Uhr UTC, BTC-Vorlauf innerhalb ±5 %, 120 Stunden, 10 % Stopp. Gleiche 61 OKX- und 185 Binance-Kandidaten wie in [M13.65](../ok65/README.md), historische Daten 01.12.2021 bis 30.11.2026. OKX-Funding weiterhin mit Vor-Minuten-Schluss statt exaktem Markpreis. Keine neue unabhängige Stichprobe. 2027 bleibt gesperrt.

Je 1.000 USDT Startkapital. Beträge in USDT über den gesamten Zeitraum, 10 Basispunkte je Seite. Stress bedeutet 20 Basispunkte je Seite abzüglich der fünf höchsten positiven Ergebnisse nach Einstiegswoche im teureren Lauf, ohne erneute Größenberechnung nach Abzug. Prozentwerte zeigen den maximalen Rückgang. Die Stichproben je Börse unterscheiden sich.

| Regel | OKX Trades | Ergebnis | Rückgang | Stress | Binance Trades | Ergebnis | Rückgang | Stress |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Funding-Schutz | 45 | 122,78 | 2,97 % | −2,90 | 138 | 283,19 | 4,90 % | 81,32 |
| Ein Signal je Woche | 38 | 114,24 | 2,95 % | 7,19 | 75 | 104,59 | 2,84 % | 24,17 |
| Umsatzlimit | 41 | 121,76 | 2,97 % | 7,24 | 132 | 231,97 | 4,51 % | 53,60 |
| Flexible Wochengröße | 45 | 119,97 | 2,95 % | 4,15 | 137 | 175,28 | 3,29 % | 55,62 |
| Beide Größenlimits | 41 | 129,41 | 2,68 % | 20,66 | 131 | 141,10 | 3,15 % | 16,42 |
| BTC-Filter für Halbierung | 45 | 117,79 | 3,31 % | −7,38 | 138 | 267,06 | 5,07 % | 54,81 |

- **Umsatzlimit** begrenzt das Nominal auf 1 % des kleineren Werts aus letzter abgeschlossener Minute und Median der letzten 60 abgeschlossenen Minuten. Fehlt ein Wert, entfällt der Einstieg. Es kann ein anderer Kandidat nachrücken.
- **Flexible Wochengröße** multipliziert die reguläre Größe mit 1, ½, ¼ usw. Maßgeblich sind tatsächlich ausgeführte Einstiege in derselben ISO-Woche UTC. Die Ausführungen werden mit den gezählten Reservierungen abgeglichen. Der Gesamtverlust einer Woche bleibt offen.
- **Beide Größenlimits** verwenden den niedrigeren Betrag. Alle drei Regeln blockieren unter 5 USDT. Claudes unabhängige Funktion prüft jede dieser Größen. Nur die beiden Kontrollen stammen unverändert aus #2383.

### Was erklärt den OKX-Vorsprung?

STX und WLD fehlen die USDT-Umsätze. Ihre Verluste im Kontrollkonto summieren sich auf 10,04 USDT. Eine zusätzliche, nachträgliche [Abdeckungsdiagnose](coverage.csv) entfernt ausschließlich diese beiden fehlenden Beobachtungen aus dem Kontrolluniversum und simuliert das Konto neu. So erzielt der Funding-Schutz mit 43 Trades +134,17 USDT und im Stress +7,22. Die Kombination mit 41 Trades liefert +129,41 und +20,66. Die Diagnose dient zur Erklärung und ist kein weiterer Strategiekandidat. Auf Binance sind alle Vorstunden vorhanden.

Der Anteil der fünf stärksten Wochen an allen positiven Wochen sinkt auf OKX von 57,11 % auf 54,66 % und steigt auf Binance von 37,38 % auf 38,57 %. Die flexible Wochengröße allein senkt ihn auf 55,02 % und 30,98 %.

## M13.68 · Offenes Ausführungsrisiko

[Ausführungsdiagnose](stress.csv) im Standardlauf. Die Kombination hält alle 172 Einstiege unter oder bei 1 % des Vor-Minuten-Umsatzes. Vier von 41 OKX- und 13 von 131 Binance-Schlusskäufen liegen darüber. Spitzenwerte sind MUBARAK mit 7,80 % und SPORTFUN mit 105,93 %. Bei Binance sind 123 von 131 Tiefenwerten vom Vortag verfügbar, drei Modellorders überschreiten 1 % dieser Tiefe. Für OKX fehlt ein vergleichbarer Tiefennachweis.

Werden alle Modellpreise eine Minute später angesetzt, sinkt das Ergebnis der Kombination auf 129,32 bzw. 135,58 USDT. Werden nur Nachteile je Ausführung gezählt, bleiben 123,52 bzw. 122,68 USDT. Die Rechnung hält Mengen, Signale und Funding konstant, passt Gebühren an und lässt keine Verbesserung des Stoppkurses zu. Minutenopens und vergangener Umsatz belegen weder echte Slippage noch ausführbare Tiefe. Bei Nullumsatz ist der Prozentanteil undefiniert.

## M13.69 und M13.70 · Marktphase und Entscheidung

[Phasenvergleich](phase.csv) innerhalb des neutralen BTC-Bands. Nur bei negativem BTC-Vorlauf die Funding-Halbierung zu erlauben kostete gegenüber dem durchgängigen Schutz 4,99 USDT auf OKX und 16,13 USDT auf Binance. Bei festen Größen entfallen −4,35 und −15,89 auf den Wegfall der Halbierung bei nichtnegativem Vorlauf. Die restliche Differenz entsteht durch Folgegrößen.

[Ergebnisse](results.csv) und [Testfamilie](family.csv). 104 registrierte plus acht neue Konten. Vierwochen-Blockbootstrap mit 20.000 Ziehungen. Höchster t-Wert 2,41, kleinster Holm-Wert 0,632. Kein Test erreicht t über 3 und beide korrigierten p-Werte höchstens 0,05. Jede OKX-Variante bleibt unter 100 Trades. Keine Freigabe oder Betriebsänderung. Nächste offene Messung ist die tatsächlich verfügbare Briefseite vor Teil- und Schlusskäufen.

## Reproduktion

Im Ordner scripts/m13/ok70 mit Python 3.11+, NumPy und pandas. Eingaben aus [seven](../seven/README.md) und [ok65](../ok65/README.md) bereitstellen. Die sieben volume-Dateien enthalten je Signal die Vorstunde in Zeitfolge. prior.csv und follow.csv trennen Umsatz und spätere Ausführungspreise. Für einen reinen Nachlauf genügen nach Bereitstellung der vorigen Eingaben folgende Befehle.

```sh
python study70.py
python -m unittest test_study70 test_stress70 independent70.test_portable
git diff --exit-code -- '*.csv'
```

Claudes ursprüngliche Tests laufen zusätzlich mit pytest in independent70. Zur Neuerhebung die vier inputs-Dateien aus dem [isolierten Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51550090424) entpacken oder collect70.py mit Partitionsnummer 0 bis 3 ausführen. Anschließend inputs70.py und die obigen Befehle ausführen. Nur öffentliche historische Archive. Keine Orders oder Änderungen an bestehenden Zeitplänen.
