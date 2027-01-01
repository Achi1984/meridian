# QT61–80 · Wie viel bringt die variable Positionsgröße?

01.01.2027 · [Vorabregeln #3488](https://github.com/Achi1984/meridian/issues/3488) auf [QT41–60 #3487](https://github.com/Achi1984/meridian/pull/3487)

**Entscheidung** · Kelly weiter als Kontrollrechnung führen. Gegen einen konstanten Faktor mit demselben mittleren Einsatz liegt die variable Größe bei einer Serie vorne und bei fünf hinten. Zwei Serien bleiben bei null. Die gemeinsame Kelly-Gewichtung von RE134 und RE81 übertrifft die feste Aufteilung nur im frühen Zeitfenster. Keine operative Änderung.

## QT61–65 · Inventar, Datenlücken und Stabilität

[Kontenübersicht](accounts.csv) · 155 Kontoeinträge aus dem Inventar vom 30.12.2026. Für 85 Serien sind 1.262 Einzelabschlüsse abgestimmt. Bei 23 fehlen Abschlüsse und bei 47 ausreichende Nachweise. Für 72 Serien mit mindestens zwei Abschlüssen werden einzeln alle Trades einmal entfernt und die beiden extremen Viertel-Kelly-Faktoren berichtet. Für 57 Serien mit mindestens drei Abschlüssen werden zusätzlich 2.000 Stichproben mit Zurücklegen in Blöcken von drei aufeinanderfolgenden Abschlüssen gezogen. Nach dem letzten Abschluss beginnt der Block wieder am Anfang. Sortierung nach Ausstieg, dann Einstieg. Bei genau drei Beobachtungen entstehen nur zyklische Umordnungen. Eine kleine Streuung belegt hier keine Präzision.

Der Faktor maximiert im beobachteten Bestand die Summe log(1 + f × r) unter 0 ≤ f ≤ 1 und wird anschließend geviertelt. r ist das Nettoergebnis geteilt durch 1.000 Referenzeinheiten. Der Faktor skaliert das beobachtete Ergebnis. Er ist keine Risikovorgabe pro Trade. zero_pct und ceiling_pct zeigen den Anteil der Stichproben an den Grenzen 0 und 0,25. q05, q50 und q95 sind empirische Quantile ohne Anspruch auf ein Konfidenzintervall.

**ALGO 120** · Neun Abschlüsse ergeben 106 von 2.000 Stichproben mit Faktor null und 1.894 an der Obergrenze. Das Verfahren wechselt hier zwischen den Extremen. Die [Sensitivität](priorities.json) wiederholt die Rechnung mit den bereits bekannten Minutenpreisannahmen 7 und 14 Basispunkte je Seite. Diese Preise sind keine Fills. Im [neu geprüften Paperstand](https://github.com/Achi1984/meridian/blob/eabbd705f63cbcb5d03230f12ed49f8dfa5b2e6d/state.json) bis 11:15 UTC weiterhin neun Abschlüsse und +68,42 USDT. Es gibt keine neue Größenentscheidung vor einem zehnten Trade.

**MT** · [Prüfstand](https://github.com/Achi1984/meridian/blob/91b6424721744f611d68b7c9a3d8fa624fb730fe/meridian-forward-mt.json) unverändert am 01.01.2027 um 03:46 UTC. Für 135 erwartete Marktintervalle sind null Zahlungen bestätigt. Die Modellreihen von RE134 enden bereits am 30.11.2026. Für RE134, ALGO 120 und MT gibt es damit keine ausreichend belegte gemeinsame Renditereihe. Es wird keine Korrelation unterstellt.

## QT66–70 · Ist das Timing besser?

306 vor dem Einstieg berechnete Faktoren aus acht Serien mit jeweils mindestens 30 früheren Abschlüssen. Sieben Serien gehören zur selben Runner-Familie und sind voneinander abhängig. Für jedes Konto werden dieselben Trades dreifach ausgewertet.

| Größenregel | Ergebnis im direkten Vergleich |
|---|---|
| Konstanter Faktor 0,25 | Variable Größe in 7 von 8 Serien besser |
| Konstanter Faktor gleich dem später beobachteten Mittelwert | Variable Größe einmal besser, fünfmal schlechter, zweimal gleich |
| Variable Viertel-Kelly-Größe | Sechs negative Summen und zwei Nullergebnisse |

Der zweite Vergleich ist eine nachträgliche Kontrolle. Er ist im Voraus nicht handelbar. Er gleicht den mittleren Faktor an, nicht Haltedauer, gleichzeitige Belegung oder tatsächlich gebundenes Kapital. timing_net ist die Differenz der linearen Nettosummen gegenüber dieser Kontrolle. Der Runner gewinnt im Vergleich 1,69 USDT und bleibt mit −3,92 USDT unter null. Bei Breadth/noUsdPegsAndBreadth beträgt der relative Nachteil 4,83 USDT. Keine Zusammenfassung doppelter Trades zu einem Depot.

## QT71–75 · Vergleich auf synchronen Modellvermögen

[Ergebnisse](portfolio.csv) · [Monatliche Modellbuchungen](orders.csv). Zwei bestehende QT01-Kurven mit internen Kosten. Gemeinsame Gewichte maximieren die Summe log(1 + x × RE134-Rendite + y × RE81-Rendite) auf zeitlich gepaarten Monaten mit x und y nichtnegativ und x + y ≤ 1. Damit fließen die gemeinsamen Kursbewegungen ein. Die Lösung wird geviertelt. Die getrennte Rechnung schätzt beide Gewichte einzeln, begrenzt ihre Summe proportional auf eins und viertelt danach. Die feste Referenz setzt je 12,5 % ein. Rest unverzinst, kein Hebel. Die Vorgabe von 25 % gilt am Anpassungstermin. Gewichte können dazwischen driften.

Nach zwölf vollständigen Monatsrenditen wird am Monatsende mit allen bis dahin bekannten Monaten gerechnet. Ausführung am nächsten Schlusskurs. Pro Umsatz werden zusätzlich 10 oder 25 Basispunkte fällig, inklusive Einstieg und Schlussverkauf. Die Kosten werden aus den Gewichten nach Gebühren berechnet. Das Optimierungsziel selbst enthält keine Prognose künftiger Umschichtungskosten. Die Portfolios sind Simulationen auf Modellvermögen. Es existiert keine Ausführung der Einzeltitel.

| 01.06.2021 bis 30.11.2026, Basisfall mit einer Sitzung Verzögerung | Endwert aus 1.000 USD | pro Jahr | größter täglicher Rückgang vom Hoch |
|---|---:|---:|---:|
| Gemeinsam geschätzt | 1.080,15 USD | 1,41 % | 2,31 % |
| Getrennt geschätzt | 1.084,07 USD | 1,48 % | 1,82 % |
| Feste Aufteilung | 1.084,07 USD | 1,48 % | 1,82 % |

Bei gemeinsamer Schätzung entfällt in 65 von 66 Monaten der gesamte investierte Anteil auf RE134. Nur am 01.04.2022 wechselt er auf RE81. Die getrennte Schätzung führt hier zur festen Aufteilung. Bei erhöhten Kosten liegen gemeinsam 1.072,29 USD und fest 1.078,84 USD vor. In allen vier früheren Szenarien liegt die gemeinsame Lösung vorn, in allen vier jüngeren hinten. Die acht Fälle variieren zwei Zeitfenster, Modellverzögerungen und Kosten. Sie sind keine acht unabhängigen Tests.

## QT76–80 · Verlustsimulation, Grenzen und Reproduktion

[Kontostress](account_stress.csv) · [Portfoliostress](portfolio_stress.csv). Je Methode und Fall 10.000 zirkuläre Blockpfade in historischer Länge. NumPy PCG64, Startwert 20270101 je Fall. Vergleichsmethoden erhalten dieselben Indizes. Je Block drei Abschlüsse oder drei Monate. Die letzten überzähligen Werte werden abgeschnitten. Für Konten werden die beobachteten skalierten Nettoergebnisse durch 1.000 geteilt und zu hypothetischen Renditen verkettet. Maker108 hat nach der Aufwärmphase nur zwei Werte und entfällt hier. Bei den Modellportfolios werden Nettomonatsrenditen inklusive Anfangs- und Schlusskosten verwendet. Historische Größen und Kosten werden mitgezogen. Die Simulation trainiert die Regel nicht in jedem Pfad neu.

loss_pct zählt Pfade unter dem Startkapital am Ende. dd95_pct bezeichnet das 95. Perzentil des größten Rückgangs, dd5_hit_pct und dd10_hit_pct den Anteil mit mindestens 5 bzw. 10 % Rückgang. Die Portfoliosimulation misst Monatsendwerte und kann zwischenzeitliche Verluste übersehen. Für den jüngeren Basisfall enden 83 von 10.000 gemeinsamen und 25 von 10.000 festen Pfaden im Minus. Das sind Häufigkeiten unter den historischen Annahmen. Unbeobachtete Krisen, offene Positionen und neuartige Ausführungsausfälle fehlen. Keine Vorhersage des realen Kapitalverlustrisikos.

Im vollständigen Klon in research/qt61-80 mit Python 3.11+, NumPy und pandas ausführen. Die erste Zeile benötigt das historische Git-Objekt. Prüfsummen schützen die verwendeten QT60-Serien und die TS61-Daten.

```sh
sh run.sh --from-clone
# Wiederholung mit lokaler Eingabe
sh run.sh
```

Zwölf Tests. [Claude #3490](https://github.com/Achi1984/meridian/actions/runs/53132022313) hat 436 Zielfunktionswerte mit einer separaten Suche bestätigt. Das Artefakt 18399270747 enthält auftrag.patch, SHA256 des Archivs c65c79e9a36cba7a98f63763fd0542ed300d42b83e854b38060e5575c5cc6259. Die [Copilot-Referenz #3491](https://github.com/Achi1984/meridian/pull/3491) im Stand cdbf4abf103ba079f9dcdc8704839bb67b6a4f8c bestätigt Endvermögen und maximalen Rückgang für 210.000 Konto- und 240.000 Portfoliopfade. Die Prüfroutinen prüfen die Rechenwege, nicht die Qualität zukünftiger Kurse. Optional mit beiden Referenzordnern ausführen, solange die Artefakte vorliegen.

```sh
PYTHONPATH=../qt41-60:../sa41-60:../sa01-20:../qt01:../qt80-claude:../qt80-copilot python references.py
```
