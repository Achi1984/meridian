# GB26–35 | Frühwarnung, Erholung und Verkaufsdruck

**Keine Freigabe.** Alle Varianten verloren im durchgehenden Test nach Kosten. GB26 erkannte eine erhöhte Wahrscheinlichkeit für einen Ausbruch, aber der erwartete Kursgewinn war zu klein. GB27 verbesserte die Nettoerwartung gegenüber GB18 um 2,20 Basispunkte je Trade. GB28 konnte Fortsetzung und Erschöpfung nicht verlässlich trennen.

[Vorabplan #2918](https://github.com/Achi1984/meridian/issues/2918) · [34 Monate](score_trio.csv) · [Monatsergebnisse](months.csv) · [Jahresabschnitte](years.csv) · [Dreimal Top 100](november.csv) · [Tageskorrelationen](corr_trio.csv)

## Vergleich über 34 Monate

Binance USD-M BCH, OP und ONDO vom 1. Februar 2024 bis einschließlich 30. November 2026. Ein Konto je Regel mit 1.000 USDT, ungehebelt, ein freier Platz und vollständige Wiederanlage. Die drei bekannten Novemberfenster mit je 100 umsatzstarken Coins sind separate Querschnittstests. Alle Zeiträume wurden bereits erforscht.

| Regel | Trades | Brutto bp/Trade | Netto bp/Trade | Ende USDT | positive Monate |
|---|---:|---:|---:|---:|---:|
| GB18 sofort | 6.009 | 4,92 | −11,00 | 0,59 | 5 |
| GB26 vor Ausbruch | 7.295 | 0,69 | −15,22 | 0,006 | 1 |
| GB27 schwache Erholung | 3.736 | 7,14 | −8,80 | 22,42 | 10 |
| GB28 Fortsetzung | 5.125 | 2,08 | −13,83 | 0,42 | 4 |
| GB28 übrige Signale | 5.130 | 2,39 | −13,56 | 0,47 | 7 |
| GB29 zweitschwächster | 5.680 | 3,84 | −12,09 | 0,48 | 6 |
| GB29 unterer Median | 5.948 | 4,40 | −11,51 | 0,47 | 7 |
| GB30 BTC und ETH voraus | 5.695 | 3,55 | −12,37 | 0,40 | 6 |
| GB31 früher Ausstieg | 29.977 | −1,17 | −17,17 | <0,01 | 0 |
| GB32 passiver Rücklauf | 2.139 | 4,43 | −5,52 | 229,55 | 13 |
| GB33 mehr fallende Coins | 4.497 | 7,03 | −8,87 | 10,00 | 6 |

Ein Basispunkt entspricht 0,01 %. Die kleinen Restwerte sind rechnerisch. Das Modell berücksichtigt keine Mindestordergrößen. Wiederholte Kosten und Wiederanlage verstärken den Kapitalverfall. Die Filter ändern die später verfügbaren Plätze und daher auch die Zahl der Transaktionen.

### GB26 bis GB28

[Frühwarnungen](alert_trio.csv) und [ergänzende Vergleichsrechnung](context26.csv). Innerhalb von 15 Minuten folgte auf 130.817 von 481.955 auswertbaren Warnungen ein regelkonformer Ausbruch. Umgekehrt lagen vor 53.321 von 65.757 Ausbrüchen Warnungen. Mehrere Warnungen können dieselbe Bewegung betreffen. Die nachträglich ergänzte Diagnose vergleicht Minuten mit nicht steigendem BTC und ohne aktuelles Basissignal nach 30 Minuten Vorlauf.

| Zeit bis zum Ausbruch | Mit Warnung | Andere vergleichbare Minuten |
|---|---:|---:|
| 1 Minute | 4,24 % | 1,75 % |
| 5 Minuten | 14,69 % | 7,54 % |
| 15 Minuten | 27,14 % | 18,18 % |

GB27 wartet fünf abgeschlossene Minuten. Die Gegenbewegung muss positiv sein und unter dem gebrochenen Tief bleiben. 11.553 Signale führten bei freiem Platz zu 3.736 Trades. 7,14 bp durchschnittlicher Bruttogewinn reichten für rund 16 bp Reibung pro Hin- und Rückweg nicht aus. GB28 erreichte bei starkem Verkaufsdruck 46,09 % positive Trades, die Restgruppe 46,18 %. Letztere ist keine gesicherte Erschöpfungsdiagnose.

### GB32 und die Umsetzbarkeit

| Fenster | Ende USDT | Doppelte Kosten | Ohne beste fünf | Ohne besten Coin |
|---|---:|---:|---:|---:|
| [November 2024](score_2024.csv) | 738,52 | 547,91 | 677,21 | 680,14 |
| [November 2025](score_2025.csv) | 1.164,08 | 980,97 | 1.066,13 | 1.126,20 |
| [November 2026](score_2026.csv) | 1.104,45 | 918,13 | 1.013,77 | 1.209,03 |
| Mittel der drei Einzelkonten | 1.002,35 | 815,67 | 919,04 | 1.005,12 |

Der [zusätzliche Ausführungscheck](checks32.json) betrachtet den ersten modellierten Fill pro aktivem Tag im Top-100-Test. Bei 63 von 81 Fällen gab es ab 250 ms nach Minutenbeginn mindestens 1.000 USDT aggressive Käufe oberhalb des Limits bei tieferem Eröffnungskurs. Im November 2026 traf das nur auf 18 von 30 Fällen zu. Die übrigen Fälle sind unsicher. Ohne eigene Orders und Warteschlangenposition lässt sich keine echte Ausführungsquote ableiten. Die Stichprobe änderte keine simulierten Trades.

## Methodik

Short bei Schluss unter dem Tief der vorigen 15 Minuten, mindestens 2,5-fachem Durchschnittsvolumen der vorigen 30 Minuten und nicht steigendem BTC über 15 Minuten. GB26 ersetzt das Ausbruchssignal durch einen Schluss im unteren Viertel der bisherigen Spanne, fallenden Fünfminutenkurs und mehrheitlich aggressive Verkäufe über fünf Minuten bei nicht steigendem BTC. Auch Warnungen ohne späteren Ausbruch zählen. GB28 verlangt Verkäufermehrheit und Schluss im unteren Viertel der Signalkerze. GB29 wählt bei gerader Zahl den schwächeren mittleren Rang beziehungsweise den zweiten Rang, sonst bei nur einem Signal diesen Coin. GB30 prüft die 15 Minuten vor der Signalkerze. GB33 verlangt mehr als die Hälfte fallender Coins über 15 Minuten und einen höheren Anteil als fünf Minuten zuvor.

Reihenfolge gemäß GB18, alphabetisch bei Gleichstand. Bei GB27/32 gilt der Rang der ursprünglichen Signalminute. Einstieg zur nächsten Eröffnung. 1,8 % Ziel und 1,5 % Stop inklusive schlechterer Eröffnung, bei Konflikt Stop zuerst. GB31 schließt nach zwei aufeinanderfolgenden Minuten mit Käufermehrheit zur nächsten Eröffnung. GB32 verkauft nach GB27 am alten Tief, nur wenn in der nächsten Minute der erste Kurs tiefer und das Hoch strikt höher liegt. Kein Ziel in der Fillminute, sofortiger Stop möglich.

8 bp je Marktorderseite einschließlich Spread und Slippage, passiver Einstieg 2 bp, Funding historisch mit vorherigem Minutenschluss als Markpreis-Näherung. Stress vervielfacht Reibung und belastendes Funding. Gutschriften bleiben gleich. Ohne fünf beste Trades wird auf dem bestehenden Pfad neu verzinst. Ohne besten Coin nach Summe der Nettorenditen wird die Vergabe wiederholt, die Marktbreite bleibt identisch. Drawdown aus abgeschlossenen Trades, Tagesrenditen einschließlich Bewertung offener Positionen. Korrelation mit GB18 im Langtest 0,622 für GB26, 0,545 für GB27, 0,703 für GB28 und 0,395 für GB32. Geringe Korrelation allein rechtfertigt keine Aufnahme.

## Reproduktion

Python 3.12 mit pandas 2.2, numpy und curl. Aus research/gb26_35 ausführen. Die drei coins-Dateien aus gb16_25 kopieren. Die dortige fetch.py lädt die jeweiligen Top-100-Archive in data. 2027 ist ausgeschlossen.

```sh
python -m unittest -q test_wave
python ../gb16_25/fetch.py
python prepare.py
sha256sum -c archive.sha256
python engine.py trio 2024 2025 2026
python summary.py
python context26.py
python audit32.py
```

Die erzeugten ledger-Dateien enthalten Ein- und Ausstiege in UTC-Minuten seit Unix-Epoche. Die 851 [Archivprüfsummen](archive.sha256) binden den Datenstand. Die letzten beiden Skripte sind explorative Diagnosen. Keine Produktionsanbindung.

## GB35 Gegenprüfung

Zwölf lokale Tests. Die Referenzen bestätigten 2.070.169 Frühwarnprüfungen einschließlich regelmäßiger Kontrollminuten, 240.598 Rücklaufprüfungen und 240.659 Fortsetzungsprüfungen. Die Zahlen enthalten überlappende Zeiträume. Kosten für 101.040 simulierte Trades separat nachgerechnet. Alle 916 GB18-Trades der Novemberkontrollen stimmten in Symbol, Zeitpunkten und Nettoergebnis mit #2917 überein.

Für python verify.py trio 2024 2025 2026 die drei path-Dateien aus gb16_25 kopieren und diese Referenzen im Python-Suchpfad bereitstellen.

- ref26.py aus [Copilot #2922](https://github.com/Achi1984/meridian/blob/d957d8e0e6f7473ccb772ce4aa1d158555d0850e/research/gb26_ref/early.py)
- ref27.py aus [Claude #2920](https://github.com/Achi1984/meridian/blob/claude/auftrag-2920-52083574733/research/gb27_ref/bounce.py)
- ref28.py aus [Copilot #2923](https://github.com/Achi1984/meridian/blob/41fe75b00c9c529f27b9f84d9619d559dbc55eb5/research/gb28_ref/continuation.py)
- refcost.py aus [Copilot #2882](https://github.com/Achi1984/meridian/blob/cca9a761bdf7401ca0c90b864407cb3fe3020c05/research/gb05_ref/cost.py)
