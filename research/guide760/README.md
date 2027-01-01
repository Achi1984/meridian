# Guide760 · Historische Prüfung #3883

[Prüfplan](PLAN.md) · [50 Einzelprüfungen und Zusatzdiagnosen](Ergebnisse.md)

**Fazit** PF173 reduziert den maximalen Rückgang realisierter Ergebnisse von 33,31 auf 20,38 USDT. Das kostet 22,59 USDT Nettoertrag. Bei dreifachen Kosten verbleiben 11,58 USDT, nach Entfernen der besten drei Trades −5,10. Die dynamische Gewichtung bleibt Forschung. Keine Aktivierung.

## Auswertung

* GT291–310 zerlegen 107 bereits bekannte zusätzliche Shorts aus Guide710 bei fallendem BTC (78 bisherige, 29 Transferfälle). Vergleich zweier benachbarter 24h-Renditen aus abgeschlossenen 4h-Kerzen vor Einstieg. BTC-Rendite und Differenz Altcoin minus BTC müssen jeweils strikt steigen. Beide Bedingungen zusammen trafen nie zu. Die Jahreszeilen mit null Fällen zeigen fehlende Beobachtungen. Die nachträgliche Einzelanalyse ist explorativ. R enthält Funding und 8/16/24 Basispunkte Kosten je Seite. Kein neuer Handelslauf.
* LF251–270 verwenden jeweils Januar bis November 2024, 2025 und 2026 sowie separat 3. August bis Ende 2023. WLD-Neutral mit Binance-BTC-Phase auf beiden Börsen (42 abgeschlossene 4h-Intervalle, ±2 %). Ausbruch auf 30 Minuten über bzw. unter die letzten 48 Kerzen, Einstieg nächste Eröffnung, 2 % Stopp, 6 % Ziel, Gegensignal oder 24 Stunden. Nominal höchstens 100 USDT, zusätzlich begrenzt auf 0,5 geteilt durch die Standardabweichung von 48 Renditen. Bei dreifachen Kosten liegt Binance bei +1,68 und OKX bei −17,33 USDT. OKX-Shorts allein bleiben bei +7,99, davon 2026 +12,36. Der ältere OKX-Zeitraum verliert bereits bei einfachen Kosten 10,23 USDT.
* PF171–180 vergleichen PF164 mit halber SOL-Größe, dynamischer Gewichtung, Tagesgrenze und Kombination. Start 1.000 USDT, gemeinsame Nominalgrenze 100, WLD zuerst. Die dynamische Regel halbiert den schwächeren Coin nach eigenem realisiertem Netto der 30 vorangegangenen vollen UTC-Tage, bei Gleichstand keinen. Gleichzeitige Ausstiege zählen gemeinsam, vor neuen Einstiegen. Ab −5 USDT kumuliert am Tag bleiben neue Einstiege bis Mitternacht UTC gesperrt. Vier Sperren in PF174, keine in PF175. Zusatzfenster 2023 wie oben sowie Dezember 2024 und 2025. PF178 kippt dort von +6,76 auf −8,58 bei doppelten Kosten. OKX 2026 mit ausschließlich aktiven Einstiegen bestätigt den geringeren Rückgang bei geringerem Gewinn. Zeitliche Überschneidungen schließen eine unabhängige Vorwärtsvalidierung aus.

## Kosten und Daten

Aktiv 11 Basispunkte je Seite, passiv im Portfolio 5 gemäß Guide710. Stress multipliziert die Modellkosten bei unveränderter Handelsfolge. Funding separat mit historischen Sätzen und angenähertem Wert zur Kerzeneröffnung. OKX-Zeitstempel maximal 60 Sekunden nach der vollen Stunde, vollständiges 8h-Raster geprüft. ex3 entfernt die drei besten Ergebnisse der jeweiligen Rechnung.

Zwei vorab bestimmte OKX-Einstiege vom 15.10.2026 mit je 0, 250 und 1.000 ms Verzögerung. Erste Beobachtung ab Zielzeit nach Börsen- und Empfangszeit, Zeitspalten relativ zur Zielzeit. 136 bzw. 95 WLD waren auf der ersten Stufe sichtbar. BPmid und BPopen messen richtungsbereinigte Mehrkosten zum Mittel- und Eröffnungspreis. Kontraktgröße und Rundung laut abgerufener Spezifikation, historisch unbestätigt. Keine Aussage über Ausstiege, tatsächliche Ausführungen oder individuelle Gebühren.

## Wiederholung aus research/guide760

```sh
python -m unittest -q
python study760.py > /tmp/guide760.md
diff Ergebnisse.md /tmp/guide760.md
```

Der Offline-Lauf nutzt die benachbarten Guide-Module und gespeicherten Tabellen. Für den Neuaufbau zuerst die Rohteile von Guide410 (0–9) und Guide210 (0–4) in deren Ordnern wiederherstellen. Dann mit Netzwerkzugang zum OKX-Archiv ausführen und pins.json sowie Tabellen vergleichen.

```sh
for i in 0 1 2 3 4 5; do python fetch760.py "$i" > "part$i"; done
python prepare760.py
```

[Archivlauf](https://github.com/Achi1984/meridian/actions/runs/53206319723) und [Buchtiefe](https://github.com/Achi1984/meridian/actions/runs/53206571612). Für den optionalen Abgleich mit python cross760.py die Referenzen [turn_ref.py](https://github.com/Achi1984/meridian/blob/ca5d9d76c4d4d9b48222e9bf8b301f4efea7fe8b/research/guide760-copilot/turn_ref.py) und [day_ref.py](https://github.com/Achi1984/meridian/blob/claude/auftrag-3884-53206187268/research/guide760-claude/day_ref.py) lokal danebenlegen. 107 Klassifikationen und 2.298 Entscheidungen stimmen überein. Das prüft zwei Teilfunktionen.
