# QT81–100 · Trend und Momentum unter gleichen Prüfbedingungen

01.01.2027 · [Vorabprotokoll #3493](https://github.com/Achi1984/meridian/issues/3493) auf [QT61–80 #3492](https://github.com/Achi1984/meridian/pull/3492)

**Entscheidung** · RE134 zuerst weiter beobachten. Kein zusätzlicher Trendfilter, keine Beimischung von Momentum und keine automatische Kelly-Steuerung. Die historischen Daten waren bereits in früheren Studien bekannt. Es gab keine Suche nach besseren Parametern. Das Programm schreibt nur lokale Forschungsberichte.

## QT81–85 · RE134 und die bestehende BTC-Trendregel

[Monatsdaten](monthly.csv) und [Gruppenvergleich](trend.csv). Für jede der acht QT01-Kombinationen aus zwei Zeiträumen, zwei Kostenannahmen und zwei internen Verzögerungen vergleichen wir risikogesteuerte RE134- und RE81-Modellvermögen. Vom ersten Schluss eines Monats bis zum ersten Schluss des Folgemonats zählt das bereits dokumentierte BTC-Ziel am Monatsanfang. Der letzte Monat ohne Folgeschluss entfällt. Der Marker bezeichnet eine Zielvorgabe. Bei verzögerter Ausführung kann die echte Position abweichen.

| Jüngerer Basisfall, Mai 2020 bis erster Schluss November 2026 | Monate | RE134 pro Monat | RE81 pro Monat | RE134 vorne |
|---|---:|---:|---:|---:|
| 50 USD BTC-Ziel | 47 | 0,919 % | 0,769 % | 26 |
| 0 USD BTC-Ziel | 31 | 0,084 % | 0,191 % | 11 |

Die einfachen Mittelwerte ergeben +15,00 bzw. −10,73 Basispunkte Differenz. In allen acht verbundenen Fällen bleibt der Richtungseffekt gleich. Die Zielvorgabe fällt mit anderen Marktbedingungen zusammen. Für einen isolierten BTC-Ertragsbeitrag fehlen die tatsächlich gehaltenen Stückzahlen und separat abgerechneten Kurse. Die Daten liefern keine Grundlage für ein nachträgliches Abschalten ganzer Monate.

## QT86–90 · Relative Stärke und Momentum

[Quelldaten](weeks.csv) aus [TS41](https://github.com/Achi1984/meridian/tree/0530aeaad859ae3c219e273d9541d68688958142/research/ts151/ts41), [Nachrechnung](momentum.csv). 53 Wochen vom 02.01.2024 bis 07.01.2025. Zwei Long- und zwei Short-Positionen zu je 25 % des Kapitals. Das Ausgangsmodell enthält Funding sowie im Basisfall 6 Basispunkte Gebühr und 5 Basispunkte Slippage je gehandelter Seite. Wir übernehmen die vorhandenen Stressrenditen unverändert. Angenommene Parität von USDT und USD, keine echte Orderbuch- oder Liquidationssimulation.

| Aus 1.000 USD | Endwert | Maximaler Wochenrückgang | Ohne fünf beste Wochen | Endwert unter Stress |
|---|---:|---:|---:|---:|
| Residual Momentum | 1.637,80 | 47,96 % | 630,96 | 1.321,55 |
| Rohmomentum | 1.183,31 | 65,64 % | 478,94 | 938,65 |

Residual Momentum erzielt rechnerisch 418,67 USD auf der Long- und 219,13 USD auf der Short-Seite. Der Bruttoertrag 674,43 USD abzüglich 186,95 USD Ausführungskosten zuzüglich 150,32 USD Netto-Funding ergibt 637,80 USD. Negative funding_paid_usd bedeuten Zufluss. Die Beträge verwenden das jeweilige Vermögen am Wochenanfang. Beim Weglassen der fünf höchsten Wochenrenditen wird der verbleibende Verlauf neu verkettet. Die Auswahl ist rückblickend und dient nur der Konzentrationsprüfung.

## QT91–95 · Unterschiedliche Ertragsquellen und Verlustwochen

[Zuordnung der Schlusskurse](marks.csv) und [16 Mischungen](diversification.csv). Für jeden Dienstag um 00:00 UTC gilt der vorherige verfügbare Modellschluss, höchstens vier Kalendertage alt. Alle 53 Intervalle werden abgedeckt. Feiertage und unterschiedliche Börsenzeiten können Korrelationen verzerren. Für jeden Vergleich werden je 500 USD zu Beginn zugewiesen. Die Teilvermögen entwickeln sich ohne Umschichtung. Interne Kosten sind in den Reihen enthalten. Die Mischung unterstellt keine weiteren Übertragungskosten.

| Basisfall mit einer Sitzung Verzögerung | Korrelation mit RE134 | Gemeinsame Verlustwochen | Gemischter Endwert | Maximaler Wochenrückgang |
|---|---:|---:|---:|---:|
| Residual Momentum | 0,091 | 10 | 1.391,22 USD | 31,46 % |
| Rohmomentum | −0,077 | 10 | 1.163,98 USD | 41,79 % |

RE134 allein hat im selben Wochenraster einen maximalen Rückgang von 3,40 %. Die geringe lineare Korrelation macht das deutlich höhere Schwankungsrisiko der Momentum-Modelle nicht wett. Der Vergleich prüft eine feste anfängliche Mischung ohne Risikoausgleich. Er weist keine statistische Unabhängigkeit nach.

## QT96–100 · Kelly, Datenabdeckung und Vorwärtsprüfung

[Wochenfaktoren](weekly.csv), [Kontrollgrößen](kelly.csv) und [Kontenstatus](eligibility.json). Jede Eingangsreihe wird einzeln betrachtet. Vor Woche i zählen nur Wochen, die strikt vor ihrem Einstieg endeten. Die unmittelbar vorherige Woche endet genau zum Einstieg und bleibt draußen. Die ersten 31 Werte führen zu keiner Größe. Danach maximiert f die bisherige Summe von log(1 + f × r) zwischen 0 und 1. Der eingesetzte Faktor ist f/4. Die Skala wirkt linear auf die modellierte Nettorendite, der Rest bleibt unverzinst. Die letzten 22 Wochen beginnen für den Vergleich erneut mit 1.000 USD. Die konstante mittlere Größe nutzt spätere Informationen und ist nur eine Diagnose.

| Endwert USD, letzte 22 Wochen | Viertel-Kelly | Fest 25 % | Gleicher mittlerer Faktor |
|---|---:|---:|---:|
| Residual | 1.012,60 | 1.012,60 | 1.012,60 |
| Residual unter Stress | 969,15 | 990,81 | 991,61 |
| Rohmomentum | 967,98 | 1.071,32 | 1.040,30 |
| Rohmomentum unter Stress | 977,63 | 1.046,01 | 1.011,91 |

Viertel-Kelly gewinnt keinen Vergleich. Die 155 Kontoeinträge aus QT80 werden unverändert mitgeführt. Acht besitzen eine längere Diagnosereihe, 77 eine kurze, 47 sind ungeklärt und 23 leer. Das ist keine neue Inventur aller laufenden Bots. [Aktualisierte Auszüge](snapshots.json) mit Git-Referenzen. ALGO 120 bis 11:30 UTC hat neun abgeschlossene Papertrades, +68,42 USDT und keine offene Position. MT vom 01.01.2027 um 03:46 UTC enthält weiterhin keine expliziten Finanzierungsbuchungen. Die Konten werden nicht zu einer fiktiven gemeinsamen Rendite verknüpft.

### Erste unabhängige Wochen

[Ausgangsstand](baseline.json) nach TS48, Regelstand 0530aeaad859ae3c219e273d9541d68688958142. Erster Einstieg am 05.01.2027, erster vollständiger Abschluss am 12.01.2027 um 00:00 UTC. Kein automatischer Sammler. [forward100.py](forward100.py) verarbeitet separat geprüfte Dezimalrenditen aus einer vollständigen CSV mit der Kopfzeile aus [forward.csv](forward.csv). In entry steht jeweils Dienstag 00:00 UTC im Format 2027-01-05T00:00:00Z, in rules der Regelstand. Keine historischen Wochen als Startguthaben oder Training. Eine erste Kelly-Auswertung ist nach 32 abgeschlossenen neuen Wochen möglich. Die Prüfsumme eines separat aufbewahrten vorherigen Berichts erkennt nachträgliche Änderungen an dessen Eingabezeitraum. Sie bestätigt nicht die Herkunft der Preise.

### Reproduktion

Im vollständigen Klon in research/qt81-100 mit Python 3.11+, NumPy und pandas. Die lokale Eingabe daily.csv.gz wird aus dem historischen TS61-Objekt gelesen. Die leere Ausgangsdatei unverändert belassen.

```sh
sh run.sh --from-clone
# Wiederholung nach lokaler Bereitstellung
sh run.sh
# Beispiel ab dem ersten Abschluss mit eigener vollständiger, geprüfter Datei
PYTHONPATH=../qt61-80:../qt41-60:../sa41-60:../sa01-20:../qt01 python forward100.py new.csv --asof 2027-01-12T00:00:00+00:00 --previous baseline.json
```

Elf lokale Tests und unabhängige Rechnungen. [Claude-Lauf 53134486505](https://github.com/Achi1984/meridian/actions/runs/53134486505) bestätigt 88 Faktoren und die Aufwärmzeiten. Artefakt 18400185221 mit auftrag.patch, SHA256 b763e87f0e678902162099fbde371ba165c823c93981340fa0ebd5c56507b62a. [Copilot #3496](https://github.com/Achi1984/meridian/pull/3496) auf 5e610980cfe0b17442e41253e6226637fbd22a94 bestätigt 16 gemeinsame Verlustzählungen, Endwerte und Rückgänge. Optional mit den getrennten Referenzordnern ausführen, solange die Quellen verfügbar sind.

```sh
PYTHONPATH=../qt61-80:../qt41-60:../sa41-60:../sa01-20:../qt01:../qt100-claude:../qt100-copilot python references.py
```
