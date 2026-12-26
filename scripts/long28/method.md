# M18.28 · Long-Gegenrechnung

Getrenntes simuliertes Long-Konto ab 1.000 USDT je Originalzeitraum, drei Plätze. Auf allen 15.278 Pfaden gilt für den Kandidaten dieselbe Zulässigkeit Z > 0 wie für den Short. Der Eingang ist ungefiltert nach Marktphase. Ausschließlich die Seite ist gespiegelt, einschließlich des Vorzeichens von Funding, des Kursrisikos und der Richtung von Stopp und Teilverkauf. Positionsauswahl, Größe und Dauer können sich dadurch unterscheiden. Es ist eine Gegendiagnose und keine neue Long-Strategie. Marktphasenbeiträge stammen aus demselben fortlaufenden Konto.

| Lag 0, einfache Kosten | 2021–23 | 2024–26 |
|---|---:|---:|
| Long, alphabetisch | −93,85 | −141,05 |
| Davon BTC seitwärts | −34,37 | −103,48 |
| Long, Mittel 10.000 zufällige Reihenfolgen | −106,82 | −140,18 |
| Davon BTC seitwärts | −52,39 | −110,15 |
| Positive Konten unter 10.000 | 0 | 0 |
| Positive Seitwärtsbeiträge unter 10.000 | 0 | 0 |

In der alphabetischen späten Simulation liegt der letzte Einstieg am 19.11.2025 UTC. Die 15-%-Kontogrenze führt zum Handelsstopp. Deshalb sind für 2026 bei dieser Konfiguration keine Long-Trades möglich. Die 141 Seitwärtsbuchungen 2025 ergeben −33,62 USDT. In den späten Zufallskonten erreichten 97,71 % mindestens 15 % Drawdown. Im Mittel entfielen auf die Seitwärtsphasen 2025 und 2026 je 140,67 und 27,69 Einstiege mit −27,95 und −3,93 USDT. Vergleiche müssen die verkürzte Exposition berücksichtigen. Nicht gebuchte Einzelsignale können unabhängig als Pfaddiagnose ausgewertet werden.

## Reproduktion

Vor jedem Zugriff Datum in Europe/Vienna prüfen, ab 01.01.2027 ohne Auswertung abbrechen. Keine Daten aus 2027. Isoliert aus diesem Verzeichnis mit bash run.sh. Abhängigkeiten sind lokale historische Arbeitsprodukte v44, d25 und audited25 (korrigierte M18.25-Ausgabe einschließlich erzeugter C++-Quellen). long.py übernimmt die M18.25-Rechenkerne und die für Long bereits vorhandenen Originalpfade, ergänzt die 151 wiederhergestellten Positionen und berechnet alle Lags aus Minutenkursen. Die ursprünglichen 15.127 Einzelrenditen bei 1× und 2× wurden abgeglichen. Der Kontolauf prüft alphabetische Ausführungen mit dem unabhängigen Ablauf des beschleunigten Zufallsprogramms auf identische Buchungen.

accounts.csv enthält die Gesamtläufe nach lag in Minuten, b 0/1 früh/spät, c Kostenfaktor und rule 0/1 ohne/mit Z. years.csv enthält die alphabetischen Kandidatenbeiträge, jeweils innerhalb der Kombination aus Einstiegsjahr und Phase um die fünf besten positiven Einstiegswochen bzw. zehn besten positiven Trades bzw. deren Vereinigung bereinigt. Fehlende Zeilen stehen für keine Trades. phase 1/2/3 bedeutet BTC-Bulle, BTC-Bär und seitwärts. random.csv enthält je Block und Kostenstufe 10.000 Konten mit Original-Seeds 18240000 bis 18249999. p3 bezeichnet die Seitwärtsbeiträge. average.csv enthält mittlere Anzahlen und Nettoergebnisse pro Jahr und Phase einschließlich aller gestoppten Läufe. Geldbeträge in USDT. Roharchive und große Zwischenprodukte werden lokal erzeugt.
