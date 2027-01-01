# BTC21–30 · Lässt sich die BTC-Freigabe übertragen?

[Vorabregeln #3520](https://github.com/Achi1984/meridian/issues/3520) · [Vergleich BTC20](../btc11-20/README.md) · [Vollständige Ergebnisse](transfer.csv)

**Ergebnis** · Die Freigabe über den letzten aufwärts gerichteten BTC-Ausbruch besteht den zeitlichen Vergleich für ALGO 120 nicht. Bei einer Minute Verzögerung und 7 Basispunkten je Seite blieben von 154 Signalen im Zeitraum Januar bis November 2024 noch 119. Der ungefilterte Verlauf brachte +22,98 %, die Freigabe −4,88 %. Der auf denselben mittleren Kapitaleinsatz skalierte Vergleich erreichte +19,25 %. Selbst das ungefilterte Ergebnis fiel ohne den stärksten Monat November auf −22,26 %. Ohne November verlor der gefilterte Verlauf 39,87 %. Keine Aktivierung.

## BTC21–25 · Gleiche Termine je Strategie

Grundlage sind die bestehenden Signale [120 Minuten](../../scripts/reversal120/paper.py) und [240 Minuten](../../scripts/reversal240/paper.py). BTC20 verwendet die jeweils letzte Richtung eines strikten Ausbruchs aus 20 vorangegangenen BTC-Tageseröffnungen. November des Vorjahres liefert die Daten für das erste Dezemberfenster. Der Richtungszustand wird ab Dezember geführt. Relevante Information ist der letzte vor dem vorgesehenen Einstieg bekannte Zustand. Ein zeitgleiches neues BTC-Open ist ausgeschlossen. Die Basistermine werden bereits vor Anwendung des Filters nach Haltedauer entflechtet. Keine Ersatzsignale für gestrichene Termine. Der komplette Nachlauf bis zum Ausstieg einschließlich 30 Minuten Verzögerung muss vor dem 1. Dezember enden.

Renditen mit vollständiger Wiederanlage, ohne Hebel, Januar bis November des jeweiligen Jahres. Basiskosten 7 bp je Seite. Bei 30 Minuten verschieben sich Kauf und Verkauf gemeinsam. Die Zeitfenster sind gemeinsame Marktphasen und keine unabhängigen Wiederholungen.

| Jahr | Modell | Alle / frei | Alle sofort | Frei sofort | Frei nach 30 Min. | Frei sofort ohne besten Monat |
|---|---|---:|---:|---:|---:|---:|
| 2024 | ALGO 120 | 154 / 119 | +25,54 % | −2,20 % | +15,81 % | −37,83 % |
| 2024 | ALGO 240 | 123 / 92 | +48,88 % | +24,92 % | +37,14 % | −34,47 % |
| 2024 | ICP 120 | 261 / 176 | −29,59 % | −26,50 % | −12,41 % | −39,64 % |
| 2024 | ICP 240 | 226 / 146 | −39,65 % | −28,48 % | −21,62 % | −42,87 % |
| 2026 | ALGO 120 | 159 / 62 | −32,48 % | +21,48 % | −0,61 % | −1,35 % |
| 2026 | ALGO 240 | 144 / 55 | −18,30 % | −1,07 % | −6,85 % | −11,40 % |
| 2026 | ICP 120 | 196 / 107 | −51,01 % | −37,40 % | −29,44 % | −39,68 % |
| 2026 | ICP 240 | 168 / 89 | −29,19 % | −18,25 % | −16,89 % | −24,26 % |

## BTC26–30 · Grenzen und Kosten

Die Zeiträume sind voneinander getrennt. 2024 kann bereits in früheren Forschungsarbeiten enthalten sein. Der separate Minutentest 2024 dient der Gegenprüfung des schnellen ALGO-120-Einstiegs. 14 bp je Seite ergeben nach einer Minute −19,50 % mit Freigabe und −0,89 % ohne Filter. Der positive Verlauf nach 30 Minuten 2024 liefert keinen Grund zur nachträglichen Auswahl der Verzögerung.

**Abrechnung** · Binance USD-M Open als Modellpreis, keine Ausführungsbestätigung für OKX. Gebühren samt Schlupf auf beide Umsätze. Funding auf das jeweilige Open nach Einstieg bis einschließlich Ausstieg. BTC20-Renditen mit voller Wiederanlage in pct, Rückgänge an Handelsenden in dd, Zusatzrechnung mit konstant 1.000 USDT Nominal ohne Wiederanlage in pnl1000. Eine Variante mit der Positionsobergrenze der laufenden Bots kann abweichen.

**Konzentration** · best_month gruppiert nach tatsächlichem modelliertem Einstiegsmonat. without_best_pct und without_largest_trade entfernen nachträglich den stärksten aktiven Monat bzw. Einzeltrade. matched_all_pct verteilt den Anteil freigegebener Signale rückblickend gleichmäßig auf alle Einstiege. Diese Berechnungen dienen der Diagnose.

**Kelly** · Jede Reihe startet separat. Ab 30 strikt vor dem jeweiligen Modelleinstieg abgeschlossenen Trades wird das empirische Viertel-Kelly aus BTC20 mit n/(n+30) multipliziert. Bis dahin und bei nichtpositivem Mittelwert bleibt der Einsatz null. Beide Seiten werden gleich lang verschoben. Bei ALGO 120 mit BTC-Freigabe und einer Minute Verzögerung 2024 ergaben 89 zulässige Zeitpunkte nur vier Einsätze und −0,56 % statt +0,004 % bei rückblickend gleichem mittlerem Faktor.

## Reproduktion

In research/btc21-30 mit Python 3.11+, NumPy, pandas und curl `sh run.sh`. [129 Archivprüfsummen](pins.txt) werden gegen das jeweilige Binance-Archiv und die veröffentlichte Prüfsumme geprüft. Download in das lokale Verzeichnis data/. Sechs Tests. Der Abgleich mit BTC20 erfasst 159 ALGO-120-Termine 2026, 62 Freigaben und alle vier Renditereihen.

Am 28.10.2024 von 20:00 bis vor 21:00 UTC enthalten ALGO und ICP je vier Viertelstunden ohne Umsatz. Die Prüfung verlangt vor jedem Einstieg 97 vollständige Viertelstunden mit positivem Umsatz. Dadurch entfällt für beide ICP-Haltedauern jeweils der Termin 29.10.2024 03:00 UTC, ohne Nachrücken. In der ALGO-Minutenreihe wich das Open am 11.10.2024 01:30 UTC ohne Umsatz von der zugehörigen Fünfminuteneröffnung ab. Kein untersuchter ALGO-120-Ein- oder Ausstieg 2024 liegt auf einer umsatzlosen Minute.
