# M14.80 · Rückblick auf M14.01–75

**Kein zusätzlicher Paperbot aus den 15 bisherigen Blöcken.** Die Long-Variante mit Konfliktveto, statistischer Pause und 4h/8h-Ausstieg bleibt die Vergleichsbasis. Für die Vollsperre bei stagnierendem oder fallendem Open Interest (OI) und positivem Funding spricht bisher vor allem der erste Korb. Die Anschlussprüfung M14.76–79 ist separat zu bewerten.

## Was die Kontrollen zeigen

Die 24 Kombinationen aus sechs Regeln und vier Körben in [M14.75](../m1475/results.csv) ergeben jeweils ein eigenes simuliertes Konto. Bei 7 Basispunkten je Seite schließen **22 von 24** positiv. Nach Abzug der fünf besten Wochen je Variante bleiben genau zwei positiv. Bei 14 Basispunkten sind es zunächst **16 von 24**, nach Abzug der fünf besten Wochen **keine**.

| Modellkosten je Seite | Positive Kombinationen | Davon positiv ohne fünf beste Wochen |
|---|---:|---|
| 7 Basispunkte | 22/24 | OI-Vollsperre in Korb 1 mit +196,48 USDT und Sperre nur bei positivem BTC-Tag in Korb 2 mit +23,37 USDT |
| 14 Basispunkte | 16/24 | 0/24 |

Der Abzug misst die Gewinnkonzentration. Er streicht nachträglich die stärksten Wochen, ohne freie Mittel neu zu verteilen. Aus dem Vorzeichen lässt sich keine Wahrscheinlichkeit für künftige Verluste ableiten. Die Varianten teilen Marktdaten und viele Trades.

## Prüfung der 15 Entwicklungsblöcke

Alle Zahlen sind historische Modellwerte in USDT, sofern keine andere Einheit angegeben ist. Die frühen Signalstudien und die späteren kapitalbegrenzten Portfolios verwenden unterschiedliche Einsatz- und Kostenmodelle. Die Zeilen dürfen nicht addiert werden.

| M14 | Prüfpunkt und Quelle | Befund und Entscheidung |
|---|---|---|
| 01–05 | [D7-Zusatzsignale](../m14/results.csv), [Markttiefe](../m14/README.md) | Bei doppelten Kosten ohne die fünf besten Wochen verbleiben −26,72 Short und −89,08 Long. Beide zurückstellen. Historische Markttiefe belegt keine heutige Ausführung. |
| 06–10 | [Paperdiagnose](../m1410/README.md) | Die Methode vergleicht identische Einstiege. Private Einzelkonten und Ausführungspreise sind im Forschungsbestand nicht vollständig nachprüfbar. Kein aktuelles Betriebsurteil. |
| 11–15 | [Rücksetzer](../m1415/results.csv) | 871 gefilterte dynamische Long-Trades erzielen +1.959,21 vor Kontobegrenzung, ohne Topwochen −1.438,79. Als Ausgangssignal erhalten. |
| 16–20 | [Dreifachwarnung](../m1420/filters.csv) | Von 868 auswertbaren Signalen sperrt der Filter 49 von 99 großen Verlusten und 180 Gewinner. In dieser Form verwerfen. |
| 21–25 | [Rotation](../m1425/reserve.csv) | Defensives Halbieren senkt den maximalen Rückgang von 14,15 auf 9,07 %, den Ertrag von 919,66 auf 651,17. Als Risikovergleich behalten. Der Wechsel auf Short verliert 733,88. |
| 26–30 | [Fehlausbruch](../m1430/accounts.csv) | Eigenständige Shorts verlieren 3.524,16 trotz negativer Wochenkorrelation. Als Absicherung zurückstellen. |
| 31–35 | [Konfliktveto](../m1435/robust.csv) | Mehrertrag +603,78. Die gepaarten 2,5- und 97,5-Perzentile liegen bei −280,99 und +1.490,25. Als Kontrolle weiterführen. |
| 36–40 | [Zeitvergleich](../m1440/contrast.csv), [ursprünglicher Zeitraum](../m1440/results.csv) | Derselbe ursprüngliche Korb mit Veto erzielt 2022–24 −1.901,14 und 2025 bis November 2026 +1.523,44. Konten starten je Abschnitt neu. Frühere Datenlücken begrenzen den Vergleich. |
| 41–45 | [Monatliche Pause](../m1445/robust.csv) | Je 206 Wochen, in Korb 2 unterscheiden sich nur 15. In beiden Körben umfassen die gepaarten Perzentilbereiche null. Die Pause bleibt eine feste Kontrolle. |
| 46–50 | [Wochenampel](../m1450/paired.csv) | Rote Wochen auslassen bringt +220,94 in Korb 1 und −292,43 in Korb 2. Keine durchgängige Sperre. |
| 51–55 | [Längere Haltedauer](../m1455/bridge.csv) | In Korb 2 entfallen acht Einstiege mit rechnerisch 312,70 Ertrag bei verlängerter Haltedauer. 4h/8h beibehalten. |
| 56–60 | [Verdrängung](../m1460/missed.csv) | Von 23 entfallenen Einstiegen betreffen 14 denselben belegten Coin und neun die Korrelation. Ein Teilverkauf behebt beide Ursachen nicht. |
| 61–65 | [Relative Stärke](../m1465/retention.csv) | Die Doppelbedingung gegenüber BTC und ETH schließt 109 von 220 großen Gewinnern aus. Als allgemeine Einstiegshürde verwerfen. |
| 66–70 | [OI und Funding](../m1470/periods.csv) | Im zweiten Korb steigt der Beitrag 2023–24 um 244,39 und fällt ab 2025 um 351,00. Der Richtungswechsel spricht gegen eine pauschale Sperre. |
| 71–75 | [Coin-Beiträge](../m1475/bridge.csv), [Segmente](../m1475/segments.csv) | ICP und SOL tragen 631,42 von 848,19 Mehrertrag in Korb 1. Die volumenbezogene Regel greift bei nur 23 von 2.285 Signalen, im vierten Korb nie. Keine nachträgliche Coin-Auswahlliste. |

## Grenzen der Prüfung

- Für alle 48 Kontoreihen in M14.75 wurden die [Wochenbeiträge](../m1475/weekly.csv) aufsummiert und die jeweils fünf höchsten Beträge abgezogen. Beide Beträge entsprechen den veröffentlichten Summen bis auf Cent-Rundung. In M14.45–70 stimmen bei 34 überlappenden Kontrollreihen die Handelszahl, das Netto und der maximale Rückgang mit M14.75 überein. Das bestätigt die Konsistenz der Ausgaben. Es sind Wiederholungen bekannter Daten.
- In den späteren Studien umfassen Korb 1 und 2 Januar 2023 bis November 2026, Korb 3 und 4 Januar 2025 bis November 2026. 2022 dient der früheren Gegenprobe und teilweise dem Anlauf. Die vier Körbe unterscheiden sich in ihren Instrumenten und teilen Marktereignisse. Der Bericht prüft gespeicherte Forschungsdaten. Laufende Bots, private Konten und 2027 blieben außerhalb der Prüfung.
- Modellkosten, 15-Minuten-Kurse und rückblickend vollständige Coin-Monate können Liquiditätsrisiken, fehlende Ausführungen und Marktausfälle nur eingeschränkt abbilden. Die Reihen berücksichtigen frühere Versuche und wiederholte Betrachtungen nicht durchgehend in einer gemeinsamen statistischen Korrektur.
- Priorität für weitere Forschung haben nachvollziehbare Auswirkungen auf Einzeltrades, Risiko und die Belastbarkeit außerhalb des ersten Korbs. Vor einer zusätzlichen Paper-Variante sollte ein fester Kandidat mit unveränderten Regeln auf zeitlich unabhängigen Daten und gegen dokumentierte Ausführungskosten geprüft werden. 2027 bleibt reserviert.
