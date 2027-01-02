# QT741–760 · Verzögerung, Volatilitätsgrenze und Verlustserien

Vorab #3927 auf #3909 mit BTC320 aus #3935. Stand 2. Januar 2027. Die historische Auswertung gibt keinen Anlass, Kelly zusätzlich zu begrenzen oder den Einstieg absichtlich zu verzögern. Das unabhängige Protokoll aus #3817 beginnt heute und endet am 31. März. Keine vorzeitige Auswertung, kein neuer Dienst und keine Änderung im Betrieb.

## QT741–745 · Konzentration

stability.csv verwendet je 1.000 USDT Sollnominal aus QT740. Historische Gegenprüfung Januar bis November 2022–25. 2026 war bereits bei der Auswahl bekannt. Die Teilgruppen schließen einander innerhalb eines Markts aus. Für ALGO markiert focus eine positive Beschleunigung in Handelsrichtung, für XRP eine nicht positive. Keine Auswahl neuer Parameter.

| Teilgruppe | Ausführungen | Netto | Doppelte Kosten | Dazu ohne drei beste Tage |
|---|---:|---:|---:|---:|
| ALGO Long mit Beschleunigung | 23 | 387,87 | 364,32 | 48,13 |
| XRP Short mit nachlassender oder gleicher Dynamik | 15 | 120,37 | 105,97 | −1,37 |

Ohne 2024 fällt ALGO im härtesten Test auf −21,27. XRP hat in der Teilgruppe 2023 und 2024 kein Signal. ex3 entfernt je Teilstichprobe die drei besten positiven UTC-Einstiegstage unter Stress. ex_cluster entfernt stattdessen alle Trades zum besten positiven BTC-Ausbruchsdatum. Diese Sensitivität ergibt +162,03 bzw. +52,15. Die Gegenproben erlauben keine unabhängige Bestätigung.

## QT746–750 · Portfolio

Separater Vergleich auf sämtlichen ursprünglichen Signalen, ohne neuen Beschleunigungsfilter. Ab 30 abgeschlossenen Gruppen bleiben 59 historische Ausführungsgelegenheiten sowie 24 im Auswahljahr. Kelly übernimmt die unveränderten QT700-Gewichte nach Kostenstufe. vol verwendet ein Viertel mal Minimum aus eins und 2 % geteilt durch BTC-Tagesvolatilität. cap wählt die kleinere der beiden Quoten. Die Signalhistorie bleibt auch nach verpassten Einstiegen diejenige der Referenz. Budget je Markt höchstens die Hälfte der Quote mal Minimum aus Kontostand und 1.000 USDT, dreifaches Nominal. In jedem Lauf startet das Portfolio mit 1.000 USDT. Das Jahr 2026 folgt ohne Neustart. Keine gleichzeitigen Positionen.

| Ab Sekunde 1 | Netto | Doppelte Kosten | Rückgang mit offenen Positionen bei normalen Kosten |
|---|---:|---:|---:|
| Kelly | 160,02 | 145,16 | 2,93 % |
| Volatilitätssteuerung | 204,21 | 186,09 | 3,67 % |
| Minimum | 157,59 | 143,22 | 2,94 % |

Unterschiedliche Expositionen. Die stärkere Rendite der Volatilitätssteuerung geht mit größerem Rückgang einher. Der kombinierte Ansatz verbessert keine der beiden Kennzahlen gegenüber Kelly.

## QT751–755 · Ausführung

137 durch QT740 festgelegte Archive. Eintritt ab Sekunde 1, 5 oder 15 unter Beibehaltung der ursprünglichen Limitpreise und des Endes vor Sekunde 60. Dies simuliert eine verspätete Aktivierung zum alten Limit. Eine mögliche sofortige Ausführung oder Ablehnung eines dann marktgängigen Post-only-Limits ist ohne Orderbuch ungeklärt. Teilmengen und aktive Ausstiege 120 Minuten nach geplantem Einstieg wie QT740. Aktiv 7 und passiv 2 Basispunkte je Seite, im Stress verdoppelt, Funding unverändert. Abbruch bei unvollständigem Ausstieg oder Verletzung der modellierten 0,5-%-Marginschwelle. Fremde Abschlüsse belegen keine eigene Ausführung. Intraday-Stress enthält die gesamte Einstiegsminute, auch vor der verzögerten Aktivierung.

Beim Minimum sinkt die Zahl der Einstiege von 59 auf 55 und 53. Die historischen Gewinne betragen 157,59, 159,82 und 158,71 USDT. Im Auswahljahr dagegen 62,65, 52,13 und 48,47. Kein belastbarer Verzögerungsvorteil. net.csv und stress.csv enthalten die Einzelereignisse. Ergebnisse ab Sekunde eins reproduzieren die QT740-Summen für Kelly und vol.

## QT756–760 · Kapitalrisiko

results.csv enthält den Rückgang in Prozent nach ausgeführten Abschlüssen (dd_close) und unter Minutenextremen (dd_open). 2026 erhält einen getrennten Schlusskursvergleich mit rechnerischer Basis 1.000 und keinen separaten Intraday-Wert. Bei der Kombination ab Sekunde eins unter doppelten Kosten gab es höchstens drei Verluste hintereinander. Keine Ausführung zählt nicht als Trade. 10.000 zirkuläre Blockziehungen von fünf aufeinanderfolgenden absoluten PnL-Beträgen mit Seed 741 und ursprünglicher Stichprobenlänge ergeben am 95. Perzentil vier Verluste in Folge und 2,46 % Rückgang nach Abschlüssen. p05 ist das fünfte Perzentil des Gesamtgewinns, below der Anteil unter Startkapital. Kein erneutes Sizing, keine unbekannten Schocks, keine Prognose der tatsächlichen Verlustwahrscheinlichkeit. Die gemessenen 3,03 % mit offenen Positionen sind separat zu betrachten.

## Wiederholung

Python 3.12 mit pandas 2.2.3, numpy 2.3.5 und curl aus diesem PR.

    git fetch origin pull/3935/head
    tmp=$(mktemp -d)
    git archive a8c978310ffb5782478502df9aaac7f796ab83e2 research/btc171-180 research/btc291-300 research/btc311-320 | tar -x -C "$tmp"
    cp -R research/qt741-760 research/qt721-740 research/qt701-720 research/qt681-700 research/qt661-680 research/qt641-660 "$tmp/research/"
    cd "$tmp/research/qt741-760"
    python -W error -m unittest
    python attribution760.py
    python stress760.py

Die 36 Kombinationen für Rückgang und Serie wurden gegen Claude-Lauf 53261556388 geprüft. Optional risk_ref.py in PYTHONPATH legen und nach der Extraktion ausführen.

    python -c "from stress760 import run; from risk_ref import risk; run(risk)"
