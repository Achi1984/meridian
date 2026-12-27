# M20.121–140 · Lohnt sich die Gewinnsicherung nach dem ersten Rücklauf?

**Keine Variante freigeben.** Im frühen Fenster verbessern die Ausstiege das Ergebnis, aber nach Abzug der fünf besten Wochen bleibt ein Verlust. Im jüngeren Fenster schneidet reguläres Halten bei beiden Kostenstufen besser ab. Auch der isolierte Short besteht den [vorab festgelegten Vergleich](https://github.com/Achi1984/meridian/issues/2950) nicht. Keine Änderung an Paperbots. Daten bis 30.11.2026 UTC, 2027 bleibt gesperrt.

## Defensives Portfolio mit 1.000 USDT Startkapital

Netto in USDT einschließlich Funding, jeweils ein eigenständiger Simulationslauf. Die Kosten gelten je Seite. Die Fenster unterscheiden sich auch beim Handelsplatz. Unterschiede lassen sich daher keinem einzelnen Faktor zuschreiben.

| Zeitfenster | Basispunkte | Halten | Fester Ausstieg | Dynamisch ganz | Dynamisch halb |
|---|---:|---:|---:|---:|---:|
| Binance 29.01.22–31.12.23 | 7 | 69,96 | 112,44 | 103,96 | 87,97 |
| Binance 29.01.22–31.12.23 | 14 | 33,44 | 56,76 | 56,00 | 45,53 |
| OKX 29.01.24–30.11.26 | 7 | 799,75 | 552,94 | 550,22 | 675,57 |
| OKX 29.01.24–30.11.26 | 14 | 732,20 | 436,72 | 429,74 | 581,83 |

Bei 14 Basispunkten auf OKX wurden 35 von 61 defensiven Longs vorzeitig verkauft. Für 11 verbesserte sich der Erlös, für 24 verschlechterte er sich. Bei gleichen ursprünglichen Größen kostete der Ausstieg bei späteren Gewinnern 371,78 USDT und sparte bei späteren Verlierern 71,40 USDT. Weitere −2,08 USDT ergaben sich durch veränderte Folgegrößen und Rundung. Der halbe Verkauf reduzierte den beobachteten maximalen Rückgang von 8,74 auf 8,44 %, kostete aber 150,37 USDT gegenüber Halten.

## Untersuchungen

- [121–125](first121.md) messen Fortsetzungen und Rückläufe für 322 Longs außerhalb von ALGO. Die beiden Kostenstufen nutzen dieselben Einstiege.
- [126–130](features126.md) berechnen die fünf Merkmale auf abgeschlossenen Spotkerzen. [Mediane](conditions.csv) bei Aktivierung sind rein beschreibend. Bei 14 Basispunkten war die Beschleunigung der späteren Gewinner über dem Aktivierungswert im frühen Fenster höher und im jüngeren niedriger als in der Vergleichsgruppe. Daraus leiten wir keine neue Schwelle ab.
- **131–135** übernehmen aus #2949 das Ausgangspaar und das defensive Paar mit Marktbreitenfilter, gemeinsamem ALGO-Limit und reduzierter Größe unter dem BTC-200-Tage-Mittel. Der feste Ausstieg reagiert nach mindestens 1 % netto auf einen späteren Rückgang auf höchstens 0,5 %. Dynamisch muss der Coin zusätzlich über eine Stunde höchstens so stark sein wie BTC und entweder an Beschleunigung verlieren (Renditedifferenz negativ) oder weniger Volumen als in der Vorstunde zeigen. Fehlende Merkmale sperren das Signal. Der Verkauf erfolgt am nächsten 15-Minuten-Open, spätestens regulär. Bei halbem Verkauf bleibt die zweite Hälfte bis zum regulären Ende. Keine Ersatztrades. Verkäufe werden vor zeitgleichen Käufen abgerechnet.
- [136–140](short136.md) vergleichen einen getrennten Short mit einer gleich großen Cashreserve. Die defensive Komponente wird linear skaliert.

[Alle Ergebnisse](outcomes.csv) zeigen die Rotation separat sowie das Paar. [Effekte](effects.csv) trennen die unmittelbare Verkaufswirkung von Größenänderungen im Paar. Der Wochenstress entfernt die fünf besten positiven ISO-Verkaufswochen ohne Neuberechnung der Größen. Gefordert sind in beiden Fenstern und Kostenstufen positives Netto auch unter Wochenstress, mehr Netto als bei der jeweiligen Haltevariante und weniger als 15 % maximaler Rückgang. Die Bewertung offener Positionen erfolgt auf beobachteten Viertelstunden. Früh fehlt im Paar eine Marke, beim Short-Mix fehlen zwei. Zwischenzeitliche Tiefs sind unbekannt.

## Nachrechnung

Die Handelslisten für Halten und festen Ausstieg werden mit #2949 verglichen. [Claude](https://github.com/Achi1984/meridian/actions/runs/52095325310) prüft 644 Ausstiegsentscheidungen, [Copilot](https://github.com/Achi1984/meridian/pull/2953) die anteilige Rechnung von 1.724 Positionen über Varianten und Kostenstufen. Beide verwenden dieselben Marktdaten. Dies ist eine Prüfung der Berechnung. Ein unabhängiger Vorwärtstest steht aus.

Python 3.11 mit den Vorgängermodulen. Absolute Pfade als Umgebungsvariablen setzen. OLD enthält die M19-Module, DATA die historischen Archive, FIXED die fixed.csv aus #2939, INPUT und BTC die input.json und btc.csv aus #2934. PREV enthält die temporären Journale und decisions.csv aus dem replay.py von #2949. Im Modulordner ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
PYTHONPATH="../m20:../m20next:../m2061:../m2081:../m20101:$OLD" python test_features126.py "$DATA" "$PREV/decisions.csv"
```
