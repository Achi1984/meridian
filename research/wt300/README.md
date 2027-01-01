# WT271–300 · SOL nach Liquidationskaskaden

**Entscheidung vom 1. Januar 2027 · Kein Einsatz.** Die unveränderte Folge verliert im günstigsten betrachteten Fall 8,40 % nach Basiskosten. Weder der zusätzliche Stop noch die Gegenbewegung verbessern das Gesamtergebnis. Die Regeln bleiben eingefroren. Keine Änderungen an iOS, Paperbots oder M19.183.

## Vier Monate mit eigener Positionsbelegung

Je 150 USDT Startkapital. Alle Endwerte enthalten Funding und modellierte Kosten pro Seite. Die Spannen umfassen mögliche Signale in 68 unbekannten Stunden. Es sind historische Modellrechnungen, keine realisierten Gewinne oder Prognosen.

| Variante | Trades | Gewinner bei 7 bp | 7 bp | 14 bp | 21 bp |
|---|---:|---:|---:|---:|---:|
| Kaskadenfolge | 152–154 | 58–60 | 130,30–137,39 | 112,91–119,07 | 97,84–103,18 |
| Folge mit Sicherung | 183–185 | 85–91 | 113,44–126,18 | 95,49–106,23 | 80,37–89,42 |
| Gegenbewegung | 152–154 | 52–54 | 111,36–117,48 | 96,49–101,80 | 83,60–88,21 |

## Warum mehr Gewinner weniger Geld ergaben

Am selben Basiseinstieg ersetzt die Sicherung in jedem modellierten Verlauf 20 spätere Zieltreffer von +2,5 % durch +0,5 % brutto. In 12 bis 13 Fällen verbessert sie den Trade. Pro Basiseinstieg verliert sie im Mittel 6,14 bis 7,01 Basispunkte Kontorendite gegenüber der Folge. Das separate Konto kann nach früheren Ausstiegen zusätzliche Signale handeln. Bei identischer Annahme über die unbekannten Stunden endet es 6,72 bis 14,29 % unter dem Basiskonto.

Die Gegenbewegung zeigt an identischen Einstiegen keine eindeutige Rangfolge. Die mittlere Differenz reicht von −3,27 bis +3,67 Basispunkten. Mit eigener Positionsbelegung endet sie jedoch 10,81 bis 18,06 % unter der Folge. Die unterschiedlichen Einstiegsgelegenheiten spielen deshalb eine wesentliche Rolle. Ein allgemeiner Richtungsvorteil lässt sich daraus nicht ableiten.

## Monatsbeiträge bei 7 bp

Jeweils auf 150 USDT normiert, bei fortlaufender Belegung nach Signalmonat. Die Werte sind keine tatsächlichen Monatsendstände. Ein Einzelwert steht für auf Cent gleiche Grenzen.

| 2026 UTC | Fehlstunden | Folge | Sicherung | Gegenbewegung |
|---|---:|---:|---:|---:|
| Juni | 2 | 138,07 | 138,40 | 143,29 |
| Juli | 23 | 148,61 | 143,35–149,22 | 148,41–150,83 |
| August | 28 | 139,60–147,20 | 139,54–149,12 | 132,90–137,95 |
| September | 15 | 153,52 | 138,29 | 132,99 |

Nur September liefert für die Folge einen positiven Beitrag. Kein Monat rechtfertigt eine nachträgliche Auswahlregel.

## Datenqualität und Gegenprüfung

2.860 von 2.928 Stunden mit Archivdatei. Von 68.111 Meldungen bleiben 68.063 nach dem Zeitabgleich. 3.570 Kaskaden ergeben nach Druck- und OI-Prüfung 1.253 Kandidaten, davon 656 mit BTC-Bestätigung. Weitere 63 Zeitpunkte in den Lücken erfüllen die Marktbedingungen und bleiben optional. Die vier bekannten Monatsersten sind enthalten. 2.266 von 2.269 Tardis-Referenzmeldungen finden eine Entsprechung unter 2.286 verwendbaren Archivmeldungen. Abweichungen innerhalb vorhandener Stunden sind in den Grenzen nicht berücksichtigt. Die Stichprobe ist teilweise vorbekannt und kein Vorwärtstest.

[Plan](PLAN.md) · [Methode und Reproduktion](METHOD.md) · [Ergebnisse](results.json) · [Stunden](coverage.csv) · [Alle Kandidaten](opportunities.csv) · [Prüfung](audit.json)

Die Kandidatendatei enthält auch blockierte und rein mögliche Einstiege. Sie ist kein Handelsjournal.

[September](https://github.com/Achi1984/meridian/actions/runs/53207064938) · [Marktdaten](https://github.com/Achi1984/meridian/actions/runs/53207114377) · [Juni bis August](https://github.com/Achi1984/meridian/actions/runs/53207177861) · [Zweiter Abruf](https://github.com/Achi1984/meridian/actions/runs/53208815681)

Alle 68 fehlenden Stunden lieferten auch am versionierten Endpunkt des gleichen Anbieters HTTP 404. [Abrufprotokoll](retry.json). Ein unabhängiger Ersatzfeed liegt für diese Stunden nicht vor.

Die Basissignale wurden mit WT240 abgeglichen. Der WT270-Vergleich reproduziert alle 283 Kandidaten und drei Endwertspannen. Die separate Dezimalrechnung bestätigt 2.157 Ausstiege. Die [Copilot-Referenz aus #3896](https://github.com/Achi1984/meridian/blob/68c6c4aeb33f3e00518431aca84711c4ad08e2c7/research/wt300-copilot/pnl300_ref.py) bestätigt 6.471 Nettoergebnisse innerhalb einer Toleranz von 10⁻¹². Sieben Tests einschließlich vollständiger Aufzählung von 64 Lückenszenarien in einem kleinen Kontrollbeispiel bestanden.

Die [Claude-Referenz aus #3912](https://github.com/Achi1984/meridian/blob/90bb8a3207296f7583f88c2a6d18bcd755736a1f/research/wt300-claude/exit300_ref.py) bestätigt alle 2.157 Ausstiegskerzen und Preise innerhalb der Rechentoleranz. Der Abgleich betrifft Ausstiege und Kosten, keine unabhängige Replikation der gesamten Signalgewinnung.
