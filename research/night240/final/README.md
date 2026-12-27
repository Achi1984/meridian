# Meridian · Morgenprüfung vom 27.12.2026

**Keine Freigabe.** [Abschlussmatrix mit 45 Einzelbefunden](matrix.csv) zu #2778 und #2826 auf dem Stand von #2790. 39 Pakete getestet, zwei dokumentarisch umgesetzt, eines unvollständig und drei empirisch blockiert. „Getestet“ bezeichnet die jeweilige Prüffrage, auch bei negativem Ergebnis. RE28 und RE29 dokumentieren Überschneidungen und Quellprüfungen in #2784. Dafür gibt es keinen eigenen Performance-Test. RE31–35 bezieht sich auf die Ergänzungen nach #2785.

## Vergleich mit #2776

[84 Zeilen einschließlich Differenzen](comparison.csv) für ALGO und Rotation 183, je sieben Varianten, zwei Kostenstufen und drei Zeit-/Börsenkombinationen. Alle zwölf ungeteilten Ausgangskonten stimmen mit M19.210 in Netto, realisiertem Drawdown und Rest nach Entfernung der fünf besten aktiven ISO-Verkaufswochen überein. Die Tabelle verwendet die volle Präzision der Fensterrechnung bis zur CSV-Rundung. USDT ab 1.000 je Lauf, historische Fundingtermine bei Perpetuals, Gebühren und modellierte Slippage je Seite. Erste Zahl 7 bp, zweite 14 bp. Früh 29.01.2022 bis 31.12.2023, spät 29.01.2024 bis 30.11.2026 UTC. Nur der variable Teil der späten Rotation wechselt zwischen Binance und OKX.

| Konto | Netto | Realisierter maximaler Rückgang in % | Ohne fünf beste Wochen |
|---|---:|---:|---:|
| Früh Rotation | −166,60 / −267,79 | 34,14 / 38,85 | −507,77 / −573,60 |
| Früh ATR-Rotation und Sechserkorb | +89,02 / +51,22 | 8,91 / 11,54 | −89,09 / −122,60 |
| Früh halbe Rotation und halber BTC-Preisproxy | −50,09 / −110,21 | 15,93 / 17,41 | −220,75 / −263,05 |
| Früh halbe Rotation und halber ETH-Preisproxy | −17,53 / −91,54 | 14,32 / 15,99 | −198,24 / −250,58 |
| Spät OKX Rotation | +1.420,50 / +1.244,43 | 11,59 / 12,71 | +652,89 / +501,65 |
| Spät OKX ATR-Rotation und Sechserkorb | +462,40 / +400,22 | 4,15 / 4,85 | +123,42 / +59,78 |
| Spät OKX halbe Rotation und halber BTC-Preisproxy | +783,84 / +689,45 | 5,41 / 5,52 | +400,22 / +318,94 |
| Spät OKX halbe Rotation und halber ETH-Preisproxy | +802,34 / +695,32 | 5,43 / 5,61 | +418,92 / +324,29 |

Bei 14 bp liegen die beiden späten Mischungen unter den geforderten 90 % des Ausgangsgewinns (1.119,99 USDT). Im frühen Fenster scheitern alle 16 Kombinationen nach Entfernung der Topwochen. Kein Modell besteht die vollständige [Prüfung über 14 Fälle](../e/gates235.csv). Für die späte OKX-Rotation bei 14 bp bleibt in 42 Verlustwochen ein Verlust von 621,30 USDT. Das separate DOGE-Konto mit weiteren 1.000 USDT gleicht fünf Wochen aus und trägt nach Entfernung seiner eigenen fünf besten Wochen +123,79 bei, früh −47,07. SOL gleicht neun Wochen aus, sein späterer Restbeitrag beträgt −115,00. Bei unverändertem Gesamtkapital hilft der halbe BTC-Preisproxy in nur einer der 42 Verlustwochen der halben Rotation. Sein Gesamtbeitrag dort fällt von +15,01 auf −3,82 nach Entfernung seiner eigenen besten Wochen.

## Ergänzte Kontrollen

- [Risiko bei offenen Positionen](risk.csv) für 1.794 Carry- und 162 Preisproxy-Abschlüsse einschließlich Kontroll- und Kostenvarianten. exit_dd bewertet eine hypothetische Glattstellung an verfügbaren 15-Minuten-Opens mit beiden Kosten und bis dahin angefallenem Funding. Bei Carry gehen beide Beine gleichzeitig ein. closed_dd verwendet nur realisierte Salden. Werte mit fehlendem Kurs oder Nullvolumen werden als fehlende Beobachtungen gezählt und ausgelassen. Die letzten Werte aller Trades stimmen mit den Journalen überein. ETH-Preisproxy spät bei 14 bp 6,98 % gegenüber 3,60 %. Das Raster kann Extremwerte zwischen zwei Zeitpunkten übersehen. Es beweist weder Ausführbarkeit noch Liquidationssicherheit. Perpetual-Open bleibt eine Näherung für den Funding-Markpreis.
- Alle 16 Carry-Läufe negativ. Beim BTC-Preisproxy spät bleiben nach fünf besten Wochen +2,12 bei 7 bp und −2,08 bei 14 bp. Bei ETH sind es −26,29 und −51,43. M19.221 bleibt unvollständig. Die [korrigierte Stichprobe](../f/sample240.csv) enthält 123.749 Meldungen auf 55 gültigen Tagespaaren, keine Überschneidung mit 87 Preisstürzen. Je Markt fehlen am 24.03.2023 fünf Spotintervalle.
- M19.228–230 bleiben blockiert. Neue synthetische Tests zu #2780 verwerfen fehlende und veraltete Quotes sowie unvollständige Tiefe. 24 archivierte ALGO-Bücher mit 0,924 bp Median-Spread stimmen mit den Rohdaten überein. Keines passt zu den 123 historischen Signalen oder geplanten Einstiegen. Es fehlen verknüpfbare Orders, Fills, Zeitstempel und Buchsequenzen. Die Lücken wurden weder geschätzt noch durch einen neuen Sammler geschlossen.
- [RE26–40](../d/README.md) mit 72 reproduzierten Referenzkonten und 180 Zusatzfällen. HA im Spot-Mix früh −140,59 und spät +123,31 bei 14 bp und 15 Minuten, spät ohne beste positive Wochen −1.171,30 als Beitragsabzug ohne Neuberechnung der Größen. DCA +533,94 und −269,30 mit nur zwei Verkäufen je Mix. Die 15-Minuten-Schlussbewertung im RE-Vergleich ist separat zu interpretieren.

## Reproduktion und Zuständigkeit

[81 geprüfte Git-Blobs und Commits](sources.csv) aus #2776, #2783, #2784, #2786, #2788 und #2790. [Testprotokoll](tests.txt) mit 67 bestandenen Tests einschließlich Grenzfällen. A–C 16 und Claude #2779 fünf, #2784 weitere 14 einschließlich Claude #2781, D fünf, E fünf, F 13, Morgenprüfung neun. Claude prüfte die Wochenrechnung und die Signalregeln. 22.272 Signalzeilen identisch. Separate Codex-Gegenrechnungen aus F bestätigen A–C und 288 Kennzahlen aus E. Für #2780 und #2782 meldeten die ursprünglichen PRs HTTP 403. Kein Copilot-Beitrag zu diesen Paketen angerechnet. Keine Aussage über die aktuelle Betriebsbereitschaft.

Für die Offline-Reproduktion Python 3.11+, pandas 2.2 und NumPy sowie die geprüften Archive voraussetzen. RE_REF ist der absolute Pfad zu research/re2635 aus dem separaten #2784-Commit 3aff244a881e6e4470019a4eb4692b1110757799. M18_LIQ enthält die Tagesdateien gemäß [Manifest](../f/m18hashes.csv). M19_CACHE ist die Archivwurzel unter /tmp wie in #2790. Aus diesem Ordner mit exportierten Variablen ausführen.

```sh
export M19_CACHE=/tmp
export M18_LIQ RE_REF
bash verify.sh
```

Die Tests regenerieren sechs CSVs in einem temporären Verzeichnis und vergleichen sie byteweise. Zusätzlich prüfen sie u. a. die 448 Einzelentscheidungen anhand der Referenzen. Keine Änderungen an den Handelsregeln oder Übernahme in den Betrieb. 2027 bleibt für die unabhängige Prüfung reserviert.
