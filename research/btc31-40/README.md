# BTC31–40 · Hält der BTC-Filter in anderen Zeiträumen?

[Vorabregeln #3527](https://github.com/Achi1984/meridian/issues/3527) · [BTC21–30](../btc21-30/README.md) · [Ergebnisse](years.csv)

**Entscheidung** · ALGO 120 mit BTC-Freigabe verliert in allen drei zusätzlichen Zeitabschnitten. Der Filter senkt 2022 den Verlust, liefert 2023 und 2025 aber niedrigere Endwerte als die ungefilterte Strategie. Die einzige positive gefilterte Periode ist das bereits bekannte Jahr 2026. Keine Aktivierung oder neue Filterwahl.

Jeweils Januar bis November mit einer Minute Verzögerung bei Kauf und Verkauf und sieben Basispunkten je Seite. Dezimalrenditen werden vollständig wiederangelegt, ungenutztes Kapital bleibt unverzinst. Die fünf Zeitabschnitte starten getrennt. Es gibt keine durchgehende Fünfjahreskurve.

| Zeitabschnitt | Alle / frei | Alle | Gleicher mittlerer Einsatz | Frei | Frei ohne besten Monat | Frei mit Kelly |
|---|---:|---:|---:|---:|---:|---:|
| 2022 zusätzlich | 242 / 99 | −79,11 % | −46,10 % | −44,18 % | −47,07 % | 0 % |
| 2023 zusätzlich | 90 / 64 | −11,74 % | −8,21 % | −16,31 % | −22,64 % | 0 % |
| 2024 bekannt | 154 / 119 | +22,98 % | +19,25 % | −4,88 % | −39,87 % | −0,56 % |
| 2025 zusätzlich | 206 / 85 | −21,65 % | −7,76 % | −26,07 % | −41,19 % | 0 % |
| 2026 bekannt | 159 / 62 | −31,43 % | −12,96 % | +16,91 % | −4,35 % | +2,37 % |

## BTC31–35 · Marktphasen

[Gruppen](phase.csv) verbinden den letzten strikten BTC-Ausbruch über oder unter 20 vorherige Tageseröffnungen mit dem Vorzeichen der BTC-Rendite über 30 Tage. Der Ausbruch muss vor dem ursprünglichen ALGO-Einstieg bekannt sein. Für den 30-Tage-Vergleich zählt der letzte abgeschlossene UTC-Tag. Die Volatilität ist die Stichprobenstandardabweichung der letzten 30 einfachen BTC-Tagesrenditen, multipliziert mit der Wurzel aus 365. Alle Größen beschreiben die Phase zum Signalzeitpunkt.

Bei positiver 30-Tage-Rendite und BTC-Freigabe betrug der mittlere Nettoertrag je Geschäft 2026 +40,65 Basispunkte bei 55 Fällen. In den drei zusätzlichen Zeiträumen waren es −87,67 bei 60 Fällen, −25,65 bei 64 und −27,73 bei 73. Selbst diese Kombination zeigt keinen stabilen Vorteil. Gruppen wurden nur nachträglich beschrieben. Fehlende Gruppen haben keine Beobachtungen.

## BTC36–40 · Übertragung und Gegenproben

- BTC36 und BTC37 übernehmen die ALGO-120-Regeln und die BTC-Freigabe aus BTC20. Das BTC-Regime startet im Dezember des Vorjahres mit November-Vorlauf. Eine Position läuft 120 Minuten. Überschneidungen werden vor der Filterung entfernt. Es gibt keine Ersatzgeschäfte.
- BTC38 berücksichtigt historische Fundingraten nach Einstieg bis einschließlich Ausstieg zum jeweiligen ALGO-Open. Ausführung als Binance-USD-M-Minutenöffnung, kein belegter OKX-Kurs. Der Stresstest verwendet 14 Basispunkte pro Seite. Auch dort bleibt nur 2026 mit Filter positiv.
- BTC39 vergleicht den Filter mit allen Signalen bei gleichem mittlerem Kapitaleinsatz. Die feste Vergleichsquote entspricht dem erst rückblickend bekannten Anteil freigegebener Signale. Die Entfernung des stärksten Einstiegsmonats ist eine Konzentrationsprüfung. Der maximale Rückgang bezieht sich auf abgeschlossene Geschäfte.
- BTC40 setzt das Viertel-Kelly aus BTC20 mit Abschlag n/(n+30) ab 30 strikt zuvor abgeschlossenen Trades je Gruppe und Jahr ein. Die Quote gilt für das aktuelle Vermögen ohne zusätzlichen Nominaldeckel. In den drei neuen gefilterten Zeiträumen blieb Kelly vollständig in Cash. Die Dateien dokumentieren auch den nachträglichen Vergleich mit konstanter mittlerer Kelly-Quote.

## Datenqualität und Reproduktion

[231 Monatsarchive](pins.txt) mit SHA256-Prüfung. Bei vier von 855 ursprünglichen Terminen war [kein belastbarer Vergleich](excluded.csv) möglich. Am 2. Mai 2022 fehlte Volumen in der Vorgeschichte beider Signale. Am 14. Januar 2025 fehlte Volumen in der Einstiegsminute. Bei der Kontrolle für 2025 wich am 29. Januar um 01:30 UTC die Eröffnung der Einminutenkerze von der volumenlosen Fünfminutenkerze ab. Das betroffene Signal um 20 Uhr wurde nach Entdeckung des Widerspruchs ausgeschlossen. Die Daten bleiben historisch und können bereits in früheren Projektstudien vorgekommen sein.

Im vollständigen Checkout in research/btc31-40 mit Python 3.11+, pandas, NumPy und curl `sh run.sh`. Sechs Tests. Abgleich der 2024-Kennzahlen mit BTC30 und aller 159 Zeitpunkte und Regime 2026 mit BTC20. Lokaler Downloadordner data/ gehört nicht in Git.
