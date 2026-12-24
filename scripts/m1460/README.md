# M14.56–60 · Schafft ein Teilverkauf Platz für neue Signale?

Plan #2438, Gegenrechnung #2439, historische Basis #2437. Kein Eingriff in Konten oder Dienste. Januar 2023 bis November 2026 mit vorbekannter Historie. 2027 ist gesperrt.

## Entscheidung

Die bisherige 4h/8h-Regel (pause) bleibt Vergleichsmaßstab. Bei 7 Basispunkten je Seite erzielt sie 1.019,63 und 819,38 USDT netto. Alle vorab definierten alternativen Long-Regeln liefern in beiden Körben weniger Ertrag und größere maximale Rückgänge. Ohne die fünf besten Wochen ist jede Variante negativ. Historische Unterschiede belegen keinen künftigen Vorteil.

### M14.56 · Verdrängung

missed.csv zeigt alle Einstiege der Basis, die bei vollständiger Verlängerung (extend) entfallen. Pro Kostenstufe 15 im ursprünglichen Korb (old, zwölf Coins), acht im zweiten (new, sechs). In 14 Fällen ist derselbe Coin belegt, in neun greift Korrelation. Der erste angegebene Grund hat Vorrang in der Reihenfolge gleicher Coin, Korrelation, vier Plätze, Kapital. Ergebnisse je Einstieg sind mit dem jeweiligen Ausstieg und Einsatz gerechnet. Leere Felder bedeuten kein Einstieg.

priority verlängert profitable Positionen nach der 8h-Prüfung bis 16h. Bei neuem Signal wird die älteste verlängerte Position geschlossen, deren Entfernung den Einstieg ermöglicht. Bei Gleichstand entscheidet das Symbol. Zeitgleiche Kandidaten werden nach Umsatz der vier abgeschlossenen 15-Minuten-Kerzen vor Einstieg absteigend, dann nach Symbol geordnet. So kehren 13 von 15 bzw. acht von acht verdrängten Einstiegen zurück. Gegenüber pause fehlen insgesamt dennoch 64 bzw. 26 Einstiege, da die geänderte Reihenfolge weitere Trades verdrängt. Die Zuordnung ist je Coin und Einstiegszeitpunkt, unabhängig vom Einsatz.

### M14.57 · Halbe Position

Nach vier und acht Stunden muss der letzte Schluss über Einstieg und Schluss eine Stunde zuvor liegen. Ansonsten wird komplett geschlossen. Bei bestandener 8h-Prüfung verkauft half die Hälfte der Stücke, den Rest nach 16h, spätestens am letzten Monats-Open. rotate ergänzt die Priorisierung aus M14.56. Verkauf und sofortiger Wiedereinstieg werden getrennt belastet. Der Rest belegt einen Platz und bleibt in der Korrelationsprüfung. Funding bis einschließlich Teilverkauf zählt voll, danach nur auf den Rest. Jede Teilabrechnung wird mit check1460 aus #2439 abgeglichen. In half gab es bei 7 bp 110 bzw. 62 Teilverkäufe. Sie senkten den durchschnittlichen Kapitaleinsatz gegenüber extend, änderten aber keinen der 23 ausgeschlossenen Einstiege.

### M14.58/59 · Umsatz und Shorts

volume.csv und volume_summary.csv vergleichen den Quoteumsatz der letzten abgeschlossenen UTC-Woche mit dem Mittel der vier davor. Je Montag Median der Quotienten vollständig verfügbarer Coins, Signal über eins. Die ersten 35 Tage Vorlauf liegen 2022. Das Signal traf in jedem Korb nur eine von fünf Spitzenwochen. net_when_signal ist eine rechnerische Teilmenge, kein neues Konto.

short.csv prüft das Fehlausbruchsignal aus M14.54. strict verlangt mindestens eine Million USDT Umsatz in der letzten Stunde, die letzte zuvor im Monat bekannte Fundingrate mindestens null und einen Rückgang vom Signalhoch zum Schluss von mindestens 0,84 Prozent des Hochs. Fehlendes Funding blockiert. Der bereits beobachtete Rückgang garantiert keine weitere Bewegung. Die Gesamtschäden sinken, beide Konten verlieren weiterhin deutlich. Im ersten Korb steigt sogar der Verlust je gebundenem Kapital und Zeit.

### M14.60 · Kapital und Unsicherheit

Je Korb und Variante 5.000 USDT, davon 1.000 Reserve, vier Plätze mit maximal je 1.000 und Korrelationsgrenze 0,8. 7 bzw. 14 Basispunkte je Seite inklusive modellierter Slippage, Funding separat. results.csv und short.csv führen den mittleren gebundenen Einstiegsnominalwert über alle Kalenderviertelstunden (avg_nominal), aufsummierte Positionsstunden (slot_hours) und Nettoertrag je 1.000 USDT für einen Tag (per1000days). Keine annualisierte Rendite. dd_pct nutzt die Bewertung zu 15-Minuten-Öffnungen. ex5 zieht fünf beste ISO-Einstiegswochen ohne Neuverteilung ab. weekly.csv umfasst 206 Wochen inklusive Randwochen pro Korb.

delta vergleicht mit pause beim selben Kostensatz. p05 und p95 sind Perzentile aus 10.000 gepaarten Ziehungen zirkulärer Vierwochenblöcke bei 7 bp (Seed 2455). Alle Bereiche enthalten null. Keine Neuberechnung der Kontopfade. Universum, Monatslücken, keine Mindestlots oder Orderbuchtiefe und vorbekannte Ergebnisse begrenzen die Aussagekraft.

**Nachträgliche Diagnose** · switch verwendet Positionswechsel bei bisheriger Symbolreihenfolge, rank nur Umsatzsortierung mit Verlängerung. switch reproduziert alle Basiseinstiege und liefert −250,72 bzw. +95,87 USDT Differenz zur Basis bei höherem Drawdown. rank bleibt in beiden Körben hinter extend zurück. Diese Zusatzläufe wurden nach Sichtung der Ergebnisse definiert. Alle vorherigen Reihen blieben identisch.

## Reproduktion

Python 3.11+, Archive gemäß ../m1455/README.md. Aus diesem Verzeichnis starten.

    python run60.py ../m1440/raw ../m1415/raw ../m1440/separate/raw
    python volume60.py ../m1440/raw ../m1415/raw ../m1440/separate/raw
    python short60.py ../m1440/raw ../m1415/raw ../m1440/separate/raw
    python -m unittest discover
    python -m unittest discover -s check1460

Die beiden Long-Kontrollen werden wochenweise mit M14.55 abgeglichen, die ungefilterten Shorts über Trades, Netto, Drawdown und ex5. Die korrigierte Konfliktlogik aus #2437 betrifft ausschließlich das frühere Mischkonto.
