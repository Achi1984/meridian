# M15.81–90 · Ausstiege, Verlustfilter, Runner, Squeeze, Kombination und Extremtest

25.12.2026 · Lead Claude (Chat) · [Vorabplan #2513](https://github.com/Achi1984/meridian/issues/2513) · [Referenz #2514](https://github.com/Achi1984/meridian/issues/2514) · baut auf [#2512](https://github.com/Achi1984/meridian/pull/2512)

> **Nachtrag 25.12.2026 (M15.91):** Im Bestand steckten Aktienkontrakte. Ohne sie fällt M15.70 im Gesamtstress auf −42 USDT, M15.71 bleibt bei +90. Von den 14 jüngsten Fällen bleiben nur fünf. Gemessene Stoppkosten liegen im Mittel bei 7,8 bp (M15.92). Details: [M15.91](../m1591/README.md), [M15.92](../m1592/README.md).

**M15.90 · Keine Freigabe, kein neuer Bot.** Keine der fünf Hauptfragen brachte eine belegte Verbesserung. M15.70 hat weiter das höchste Netto, M15.71 hält Extrembedingungen am besten aus. Beide brauchen neue Daten, keine weiteren Varianten auf demselben Bestand.

| Variante | Trades | Netto USDT | Rückgang | Teiljahr 2026 | Gesamtstress | Ohne beste 5 % | Differenz je Woche (99 %) |
|---|---:|---:|---:|---:|---:|---:|---:|
| M15.70 | 554 | 3.211 | 7,2 % | 139 | 31 | −41 | Referenz |
| M15.82 Gewinner-Shorts bis 240 h | 494 | 2.835 | 9,5 % | −80 | 35 | −187 | −1,44 (−8,41 bis 4,45) |
| M15.83 Verlustfilter | 444 | 2.156 | 7,7 % | 230 | −26 | −62 | −4,03 (−11,83 bis 1,86) |
| M15.84 Zweistufiger Einstieg | 554 | 2.030 | 7,5 % | 108 | −222 | −558 | −2,35 (−6,40 bis 1,09) |
| M15.86 Runner-Long | 1.243 | −700 | 67,5 % | 585 | −4.291 | −19.884 | gegen Kasse −2,67 (−33,97 bis 29,69) |
| M15.88 K1 | 554 | 2.769 | 7,4 % | 304 | 318 | 210 | −1,19 (−7,68 bis 4,00) |

Bei 84 und K1 ist die Wochendifferenz auf gleiches Nominal skaliert.

## M15.81 · Enden Gewinner zu früh?
Im Mittel kaum. [Gruppen](exit_groups.csv) · [Einzelfälle](exits.csv)
- 240 Shorts gewannen bis zum Zeitende: 14,1 % Kursgewinn bei zwischenzeitlich 20,8 %. In den fünf Tagen danach kamen im Mittel nur 1,2 Punkte dazu.
- 235 Shorts wurden gestoppt. 29 % davon wären nach 120 Stunden im Plus gewesen, im Mittel lagen sie dann aber bei −9,4 % gegenüber −9,8 % beim Stopp. Der Stopp kostet also im Schnitt nichts.
- 9 gewinnende Longs verloren in den fünf Tagen danach im Mittel 14,8 Punkte. Zu wenige Fälle für eine Regel.

## M15.82 · Shorts länger halten
75 der verlängerten Shorts liefen auf den Einstieg zurück, 60 Trades weniger durch belegte Plätze. Mehr Rückgang, weniger Netto.

## M15.83 · Verluste vorhersagen
AUC außerhalb des Trainings 0,49, also nicht besser als Zufall. Die 150 aussortierten Signale brachten im Mittel 8,28 USDT, die behaltenen 4,87. **Mit diesen elf Merkmalen sind Verlusttrades vorab nicht erkennbar.**

## M15.84 · Squeeze-Schutz
Die zweite Hälfte wurde bei 56 % der Shorts ausgeführt. Das Warten kostet mehr Gewinn, als es Squeezes vermeidet.

## M15.85 und 86 · Runner
[560.119 Coin-Tage](runner_detection.csv), Grundrate für +50 % in zehn Tagen 3,0 %.

| Signal | Trefferquote | Erkannte Runner | Vielfaches |
|---|---:|---:|---:|
| 20-Tage-Ausbruch | 4,9 % | 14,1 % | 1,6 |
| Dreifacher Umsatz | 6,9 % | 17,9 % | 2,3 |
| Beides | 8,2 % | 7,2 % | 2,7 |

Das Signal wirkt in jedem Jahr (2,5- bis 2,9-fach), trotzdem scheitern gut neun von zehn. Gehandelt verliert es: 1.005 von 1.243 Trades im Stopp, 67 % Rückgang. Der Betrag hängt an wenigen Trades: [sechs Fälle mit Datenlücke](runner_data_end.csv) zählen zum letzten bekannten Open und tragen +726 USDT bei, davon SYN allein 705. Werden alle 55 Kandidaten mit Datenlücke vorab entfernt, liegt das Netto bei −1.627. **Die genaue Höhe ist daher nicht belastbar, die Ablehnung schon.** Der Universumsfilter ist weit und enthält auch Aktien- und Indexkontrakte.

## M15.87 · Ergänzung
Wochenkorrelation von M15.77 und Runner-Long −0,14. Zwei halbe Konten ergeben 1.213 USDT bei 25 % Rückgang auf Wochenbasis. Niedrige Korrelation hilft nicht, wenn ein Teil verliert.

## M15.88 · Zurückgehaltene Fälle
| Regel | 53 Fälle netto | je Trade (95 %) | davon 14 nach 10.09. |
|---|---:|---:|---:|
| M15.70 | 570 | 10,75 (−2,72 bis 26,45) | 9 |
| M15.73 | 437 | 8,25 (−3,36 bis 22,19) | −3 |
| M15.77 | 258 | 4,87 (−5,54 bis 16,86) | −31 |
| K1 | 215 | 4,06 (−5,54 bis 15,08) | −29 |

Der Vorteil der Volatilitätsgröße aus M15.77 wiederholt sich hier nicht.

## M15.89 · Extremtest
[Alle Werte](extreme.csv). Netto, in Klammern ohne beste 5 %.

| Bedingung | M15.70 | M15.71 | M15.73 | M15.77 | K1 |
|---|---:|---:|---:|---:|---:|
| Normal | 3.211 (−41) | 2.565 (533) | 2.839 (437) | 3.126 (56) | 2.769 (210) |
| Einstieg 1 h später | 2.776 (−326) | 2.420 (441) | 2.693 (382) | 2.866 (−180) | 2.723 (151) |
| Doppelte Kosten | 3.051 (−192) | 2.401 (378) | 2.675 (283) | 2.967 (−92) | 2.608 (60) |
| Funding ungünstig | 2.674 (−526) | 2.110 (105) | 2.377 (12) | 2.633 (−379) | 2.338 (−181) |
| Stopp +200 bp | 1.852 (−1.399) | 1.278 (−755) | 1.544 (−857) | 1.919 (−1.151) | 1.604 (−955) |
| Alles zusammen | 906 (−2.229) | 584 (−1.387) | 851 (−1.448) | 1.103 (−1.898) | 983 (−1.541) |

Alle bleiben netto positiv. Ohne die besten 5 % halten nur M15.71 und M15.73 auch spätem Einstieg, doppelten Kosten und ungünstigem Funding stand. Größte Schwachstelle ist die Ausführung am Stopp.

## M15.90 · Paper gegen Backtest
Lesender Abgleich der [drei D2-Demotrades](paper.csv) vom 16. bis 20.12. mit Börsenkerzen.
- **Signale:** Einstiege, Ausstiege und Stopps folgen der Regel. Kein falsches und kein fehlendes Signal vom 15. bis 23.12.
- **Ausführung:** 10 bis 14 Minuten nach Tagesbeginn. Abweichung je Trade −3,14 bis +4,64 USD, Summe +3,94.
- **Kosten fehlen:** Startkapital 100.000 plus gebuchte Handelsergebnisse 2.192,09 ergibt genau den Kontostand 102.192,09. Das Demo-Konto zieht also weder Gebühren noch Funding ab. Bei angenommenen 5 bp je Seite wären das für D2 rund 12 USD, für den pausierten Full-Risk-Agent rund 605 USD. Für Gold-CFD kommt statt Gebühr ein Spread in Frage, dessen Höhe offen ist.
- **Folge:** Demo-Ergebnisse sind zu hoch und vor jeder Bewertung um Kosten zu bereinigen, auch am 02.01. und 15.02.
- Funding der drei Trades **nicht geprüft**, das Archiv für Dezember fehlt noch. Der Listing-Forward P2 hat noch keinen Trade.

## Wie viele neue Fälle braucht eine Entscheidung?
Streuung je Trade rund 40 USDT, Mittel 5,26 (M15.70 ohne Schutz). Für 80 % Aussicht auf einen Nachweis bei einseitig 5 % sind rund 355 unabhängige Trades nötig, bei 239 Trades wie 2025 also etwa eineinhalb Jahre. Näherung ohne Berücksichtigung gemeinsamer Marktbewegungen.

## Codex-Prüfung und Korrekturen
Die erste Fassung wies für M15.86 −2.300 USDT aus. Drei Hinweise wurden umgesetzt:
1. Nachkauf in M15.84 hängt nicht mehr vom späteren Stundenhoch ab.
2. Positionen mit Datenlücke bleiben im Kontoverlauf, statt rückwirkend zu verschwinden.
3. Füllanteile stammen aus dem normalen Kostenlauf.

Dabei fiel ein weiterer eigener Fehler auf: Wechsel des Fundingintervalls und fehlende Markpreise galten als Datenlücke. Das traf vor allem stark steigende Coins. Ein fehlender Markpreis wird jetzt durch den Stundenkurs ersetzt. Das weicht vom Vorabplan ab, der dazu nichts festlegt. M15.76–83 und K1 blieben unverändert, keine Entscheidung ändert sich. Die korrigierte Fassung hat keine zweite Codex-Prüfung.

## Reproduktion
    python run90.py TAGE raw1580.jsonl.gz
    python fetch86.py TAGE PREFIX 0   # und 1
    python runner90.py TAGE PREFIX
    python -m unittest test90
    python -m unittest check1590.test_reference
