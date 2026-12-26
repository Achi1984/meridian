# M19.31–32 · Open Interest, Funding und Liquidationen

**Der durchschnittliche Nettobeitrag unterscheidet sich kaum.** Das Open Interest stieg vor 68 und fiel vor 47 der 115 abgeschlossenen ALGO-Long-Trades mit Kaufdruckfilter. Beide Gruppen verloren im älteren Abschnitt bis Ende 2023. Ein zusätzlicher OI-Filter ist durch diese Auswertung nicht begründet.

| Binance OI über 1 h | Trades | Gewinner | Netto USDT | Netto je Trade | Mittel in Basispunkten | Bis 2023 netto | Ab 2024 netto |
|---|---:|---:|---:|---:|---:|---:|---:|
| Steigend | 68 | 35 | +337,99 | +4,97 | +51,95 | −119,90 | +457,90 |
| Fallend | 47 | 32 | +234,07 | +4,98 | +50,98 | −17,91 | +251,98 |

[Alle Gruppen und Jahre](groups.csv). Grundlage ist der durchgehende Kontopfad full_long_7 mit 7 Basispunkten je Seite und vollständigem OKX-Funding ab 26.02.2022. Die Größen stammen aus diesem Konto und können daher von neu gestarteten Pfaden abweichen. Gruppen beschreiben die tatsächlich gebuchten Modelltrades. Sie simulieren keine Neubelegung frei werdender Plätze. mean_bp ist das arithmetische Mittel des Nettoergebnisses relativ zum jeweiligen Einstiegsnominal.

Das [Binance-Vision-Archiv](https://data.binance.vision/?prefix=data/futures/um/daily/metrics/ALGOUSDT/) lieferte 109 Tagesdateien mit bestätigten SHA-256-Prüfsummen. Verwendet wurden zwei exakte Werte von sum_open_interest in Kontraktmenge, 65 und 5 Minuten vor dem Einstieg. Der Zeitpuffer ist eine Modellannahme. Die historische Empfangszeit der OI-Meldung liegt nicht vor. Ein OI-Anstieg allein trennt keine neuen Long- von neuen Short-Positionen.

Bei letzter bekannter negativer OKX-Rate ergaben 51 Abschlüsse +169,53 USDT, bei nichtnegativer Rate 64 Abschlüsse +402,54 USDT. Es zählt die letzte Rate vor dem Einstieg, höchstens acht Stunden alt. Jede der vier Untergruppen aus OI-Richtung und Funding-Vorzeichen wird nach Abzug der jeweils drei größten positiven Beiträge negativ. Die Spalte no3 verwendet dafür die jeweiligen Gruppengewinner ohne erneute Kapitalverteilung. Die Teilsummen der Stresstests sind nicht additiv.

## Reale Liquidationsmeldungen

Das öffentliche Binance-Vision-Verzeichnis für ALGOUSDT unter liquidationSnapshot enthielt keine historischen Dateien. Die frei verfügbaren [Tardis-Tagesdateien](samples.csv) für den ersten UTC-Kalendertag jedes Monats deckten vier von 115 Einstiegen ab. Berücksichtigt wurden nur Binance-Futures-Meldungen zur gleichen Kontraktkennung mit Ereigniszeit in der letzten Stunde vor dem Einstieg und einer lokalen Empfangszeit ebenfalls vor dem Einstieg.

| Einstieg UTC | OI | Funding | Kaufmeldungen | Verkaufsmeldungen | Netto USDT |
|---|---|---|---:|---:|---:|
| 01.05.2022 02:30 | fallend | negativ | 2 | 3 | +13,21 |
| 01.04.2026 06:45 | fallend | nichtnegativ | 43 | 5 | +10,69 |
| 01.09.2026 04:15 | steigend | nichtnegativ | 4 | 2 | −10,87 |
| 01.12.2026 01:30 | steigend | negativ | 4 | 0 | +14,58 |

Die Häufigkeiten zählen empfangene Meldungen, keine vollständigen Börsenvolumina. Ein Datenbestand ohne gemeldeten Verkauf garantiert nicht, dass es keinen gab. Für die anderen 111 Stunden fehlen Dateien. Die vier Monatsanfänge liefern keine belastbare Schätzung des zusätzlichen Nutzens.

## Reproduktion

Vor 2027 Wiener Zeit mit Python 3.12 und curl im aktuellen Verzeichnis. Der erste Pfad ist ein lokaler Cache für die Tagesdateien und den Zuordnungsnachweis matched.csv. Die beiden nächsten Pfade verweisen auf das Journal und die lückenlose OKX-Reihe. samples.csv enthält die öffentlich erreichbaren Quellen und die lokalen Prüfsummen.

```sh
python -B -m unittest -q
python -B context.py /tmp/m194ctx /tmp/m194out/trades.csv /tmp/m194/ALGO.json .
```
