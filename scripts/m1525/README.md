# M15.21–25 · Wie viel Gewinn bleibt bei weniger Risiko?

**Entscheidung vom 24.12.2026** · Keine der Varianten erfüllt die vorab festgelegten Bedingungen für einen neuen Vorwärtstest. Die bestehende Referenz und alle laufenden Systeme bleiben unverändert. 2027 ist reserviert.

[Vorabplan #2477](https://github.com/Achi1984/meridian/issues/2477) · [Claude #2478](https://github.com/Achi1984/meridian/issues/2478) · [Referenz](../m1520/README.md) · [Übersicht](summary.csv) · [66 Kontoläufe](runs.csv)

## M15.21 und M15.22

[65 Signaltermine](signals.csv) mit gleichem UTC-Listingtag gemäß M15.11. Binance-Kurs D29 unter D1, Short am Tag 30 über das OKX-Buch. Jeder Lauf startet mit 5.000 USDT, maximal vier Positionen à 250 USDT, 120 Stunden oder 10 % Nettostopp. DD ist der maximale Rückgang auf Stundenbasis. Alle Ergebnisse in USDT nach Funding und modellierten Kosten.

| Variante | Trades | Netto | DD | Ohne Top 5 | Kombinierter Stress |
|---|---:|---:|---:|---:|---:|
| Referenz |47|424,64|3,80 %|−29,11|−100,34|
| OI steigt |25|350,94|2,17 %|6,24|−61,76|
| Umsatz und Tiefe |4|65,81|0,80 %|−41,46|−16,82|
| Nur Anlaufzeit |44|395,57|3,82 %|−58,18|−127,38|
| Nur Umsatz |10|192,95|1,16 %|−81,06|−69,57|
| Nur Tiefe |5|91,66|0,80 %|−41,46|−16,82|

OI vergleicht die offene Kontraktmenge am Vortag um 23:45 mit 00:00 UTC. 22 Trades entfallen, darunter zehn der 17 Stopps. Mit 14 statt 7 Basispunkten je Seite bleiben 344,90 USDT, ohne Einstiege 2025 bei regulären Kosten 238,50. Geringere Marktteilnahme kann den Rückgang allein schon verringern.

Umsatz ist der mittlere Tagesumsatz D24–28, Tiefe die kleinere Buchseite innerhalb 1 % im letzten verfügbaren Snapshot D29. Beide müssen mindestens den jeweiligen Median der strikt früheren Termine erreichen, mindestens fünf vollständige Paare. Claudes unabhängige Implementierung stimmt bei allen 65 Entscheidungen überein. Nach der Anlaufzeit passieren nur fünf Trades die Tiefe und vier beide Bedingungen. STRK, AEVO, W und LINEA sind die einzigen Fälle, keiner stammt aus 2026. Die Auswahl anhand nachträglich vollständiger Archive kann die Stichprobe verzerren.

## M15.23 und M15.24

[Einzeltrades mit Ausstiegsgrund](trades.csv). Auslösung auf Stundenopens, Ausführung eine Stunde später. Der bestehende Stopp bleibt bis zum Ausstieg wirksam. Die Stundenkerzen erlauben keine exakte intrastündliche Rekonstruktion.

| Regel | Frühere Ausstiege | Netto | DD | Verbesserungen | Verschlechterungen |
|---|---:|---:|---:|---:|---:|
| +5 % über drei Stunden |25|227,29|2,41 %|128,53|−325,88|
| Ab 10 % Kursgewinn fünf Prozentpunkte zurück |16|247,93|2,63 %|88,97|−265,67|
| Fix ab 10 % Kursgewinn |23|199,01|2,76 %|133,79|−359,42|

Die letzten beiden Spalten summieren positive und negative Differenzen zur Referenz je Coin. Bei ZAMA allein kosten Squeeze-Regel und Rücklauf jeweils 90,24 USDT. Der Kursanstieg ist ein Warnsignal, kein Nachweis einer Short-Liquidation.

## M15.25 · Grenzen

OI und Liquidität gemeinsam liefern zwei Trades (+107,27), mit Squeeze und Rücklauf +48,53. Bei zwei Trades ist der Rest nach Entfernung positiver Wochen kaum aussagekräftig. Stress entfernt Einstiege 2025, verdoppelt Kosten, belastet Stopps zusätzlich mit 50 Basispunkten und streicht anschließend die fünf besten positiven Einstiegswochen ab Montag UTC ohne Nachbelegung. Die historischen Vergleichsmediane bleiben gleich.

Gepaarter zirkulärer Bootstrap über 262 Kalenderwochen einschließlich Leerwochen, 5.000 Ziehungen zu Vierwochenblöcken, Seed 1520. Differenz je Woche zur Referenz, Bonferroni-korrigierte 97,5%-Intervalle je Hauptvergleich. OI −0,281 [−1,995 bis +0,995], Liquidität −1,370 [−3,748 bis +0,656]. Beide Untergrenzen liegen unter null. Weitere Vergleiche explorativ mit 95 %. Wiederverwendung der bekannten Stichprobe aus M15.20, keine unabhängige Bestätigung. Auch ein DD unter 20 % reicht damit nicht für eine Freigabe.

## Reproduktion

Im Verzeichnis scripts/m1525 mit denselben Archiven und Nachbarstudien wie in M15.20, Python, NumPy und pandas. Der Lauf prüft alle sechs Referenzszenarien auf Netto, DD und Rest sowie die Liquiditätsentscheidungen gegen die zweite Implementierung.

    python run25.py .. ../raw1510 ../raw40 ../raw15 ../raw65
    python -m unittest discover
