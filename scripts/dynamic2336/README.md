# Wie schützen wir Tag-60-Shorts vor großen Verlusten?

[Regeln vorab](https://github.com/Achi1984/meridian/issues/2336) · [Vergleich](https://github.com/Achi1984/meridian/pull/2335) · [Daten](https://github.com/Achi1984/meridian/actions/runs/51432768171) · [Claude](https://github.com/Achi1984/meridian/issues/2338)

**Keine Variante erfüllt alle Kriterien.** Dieselben 549 historischen Signale bis November 2026, 120 Stunden ab 00 UTC, maximal 100 USDT Bruttonominal je Signal. 2027 bleibt gesperrt. Summierte Modellgewinne in USDT ohne Wiederanlage. Keine Margin- oder Liquidationssimulation, kein Gesamtportfolio. Überlappende Positionen beanspruchen zusätzliches Kapital. Ergebnisse unter −100 sind keine finanzierbaren isolierten Kontoverläufe.

| Regel | Trades | Netto | Schlechtester Trade | Stress |
|---|---:|---:|---:|---:|
| Halten |549|661,95|−175,43|−33,75|
| 10 % Stopp |549|166,06|−16,05|−433,37|
| Volatilitätsstopp |549|237,02|−108,06|−394,64|
| Squeeze-Ausstieg |549|378,58|−109,82|−265,26|
| Größe nach Tiefe |521|571,57|−88,34|27,36|
| Gewinn nachziehen |549|494,67|−175,43|−75,09|
| ETH nach BTC-Phase |549|583,80|−175,43|−112,02|
| Kombination |521|277,03|−25,00|−140,17|

Stress verdoppelt Kosten von 10 auf 20 bp pro Seite und entfernt danach die fünf besten Einstiegswochen der jeweiligen Variante. Funding über Markkurse nach Einstieg bis einschließlich Ausstieg. Identische 549 Referenzergebnisse je Kontrollregel wie in #2335. Zirkulärer Bootstrap, 10.000 Vierwochenblöcke-Ziehungen mit Seed 2336 und Nullwochen, Kalender ab 29.11.2021, Monatsende November 2026, Schnitt Januar 2024. Alle 95%-Intervalle der gepaarten Wochenunterschiede zu Halten umfassen null. Historische Auswahl und Mehrfachvergleiche erlauben keinen unabhängigen Nachweis.

## Was die Ergebnisse erklärt

- Tiefe begrenzt das Nominal auf 0,1 % der kleineren Buchseite bei ±1 % am Vortag. 28 fehlende Messungen bedeuten Cash, 27 davon früh. Der kombinierte Stress liegt bis 2023 bei −98,47 und später bei +16,17. Gepooltes Intervall des Unterschieds zu vollem Halten −2,56 bis +1,93 USDT je Woche.
- Nachträgliche Kontrolle in exposure.csv. Gleiches kumuliertes Nominal von 35.689,71 über 521 identische Fälle liefert gleichverteilt +358,52 statt +571,57 nach Tiefe. Differenz +213,05. Diese Skalierung ist eine rückblickende Zerlegung, kein handelbarer Parameter und keine Angleichung von Volatilität oder gleichzeitiger Margin. Gleichverteilung auf sämtliche 549 Fälle ergibt +430,32.
- Volatilitätsstopp bei zweimal der Stichproben-Standardabweichung aus 14 täglichen Open-Renditen bis D−1, begrenzt auf 8 bis 30 %. INUSDT vom 06.10.2025 zeigt das Ausführungsrisiko. Einstieg 0,12612, Schwelle 0,163956. In Minute 6120 lief der Kurs von 0,12247 auf ein Hoch von 0,27999. Folge-Open 0,26221, Ergebnis −108,06. Der Stopppreis garantiert keinen Ausführungspreis.
- Trailing nach 10 % Rückgang, jeweils 5 % über dem bisherigen Tief ab der Folgeminute. Erhöht die Zahl positiver Trades von 315 auf 352, reduziert das Netto um 167,28. 148 vorzeitige Squeeze-Ausstiege, darunter 40 spätere Gewinner im Minus. Preisänderung ab 3 % und Taker-Kaufanteil ab 60 % des USDT-Umsatzes in abgeschlossenen 60 Minuten, dazu OI am Vortag steigend oder letztes Funding negativ. Diese beiden Größen bleiben statisch. Frühestes Ausstiegs-Open i+2 nach Minute i.
- Stopps zum Maximum aus Schwelle, Open der Triggerminute und Folge-Open, Funding bis Folge-Open. ETH bei BTC über +5 % in 30 Tagen mit halbem Altcoin-Nominal innerhalb des Gesamtbudgets, sonst kein Hedge. Kombination nimmt frühesten Ausstieg, bei Gleichstand den höheren Rückkaufpreis. ETH schließt gleichzeitig. Keine Optimierung der Schwellen.

## Reproduktion

Python 3.12, numpy 2.3.5, pandas 2.2.3 im Forschungsordner. Die eingefrorenen Ergebnisse funktionieren ohne Datenabruf.

~~~sh
cat ledger.part0? > ledger.csv
python -m unittest test_dynamic
python study.py
python attribution.py
python exposure.py
git diff --exit-code -- summary.csv attribution.csv exposure.csv
~~~

Für die vollständige Neuberechnung die acht raw-Dateien aus Lauf 51432768171 entpacken und mit sha256sum -c raw.sha256 prüfen. Im Quellordner days0.csv bis days7.csv aus Lauf 51344183535, extra0.jsonl bis extra7.jsonl aus 51430150730 und unter stop/ die cases-Dateien aus #2335. Dann python freeze.py QUELLORDNER und python verify.py QUELLORDNER/stop. Roharchive laufen ab. collect2336.py mit Index 0 bis 7 ruft öffentliche Kurse neu ab. Beim ersten Abruf verhinderten Millisekundenversätze bei ETH vollständige Zuordnungen. Der finale Lauf normalisiert auf Sekunden wie #2332 und prüft das Achtstundenraster.

Mit Claudes scripts/audit2336 im Importpfad prüft python crosscheck.py QUELLORDNER die Zeitpunkte. Die Referenzfunktionen wurden an die vorab festgelegte Aktivierung und Ausstiegsrichtung angebunden. 549 Zeitpaare stimmen überein. Das prüft Signale, keine unabhängige Beschaffung der Rohdaten.
