# Meridian 15 · Halbzeitaudit M15.46–50

**24.12.2026 · Keine neue Freigabe.** Tag 7 hat im Binance-Vergleich das höchste Short-Netto, Tag 30 den kleinsten Verlust im kombinierten Short-Stress. Keiner der acht korrigierten Vergleiche belegt eine Überlegenheit gegenüber Tag 30. Bei OKX bleibt der listingabhängige Ausstieg die Referenz. Die neuen Filter verwerfen zu viele profitable Trades. Laufende Verfahren bleiben unverändert. 2027 ist reserviert.

[Vorabplan #2492](https://github.com/Achi1984/meridian/issues/2492) · [Claude #2493](https://github.com/Achi1984/meridian/issues/2493) · [Stundenarchiv D7](https://github.com/Achi1984/meridian/actions/runs/51675118436)

## M15.46 · Lassen sich Verluste vor dem Einstieg erkennen?

[112 Einzelfälle](okx_features.csv) · [Mediane](okx_profiles.csv) · [Ausschlüsse je Jahr](okx_filters.csv). Untersucht wurden die 112 D30-Shorts mit bedingtem Ausstieg aus M15.36. Merkmale vom Binance-Markt vor dem OKX-Einstieg. Keine nachträgliche Optimierung der Schwellen.

| Merkmal | 55 Gewinner | 57 Verlierer |
|---|---:|---:|
| Kurs D1 bis D29 |−39,96 %|−43,72 %|
| Open Interest über 24 h |+0,96 %|−0,76 %|
| Letztes Funding |0,005 %|0,005 %|
| Mittlerer Tagesumsatz D24–28 |57,57 Mio.|29,85 Mio.|
| Kleinere Buchseite innerhalb 1 % |119.025|113.306|
| Streuung der 15-Minuten-Renditen |0,742 %|0,757 %|

Der OI-Filter über 24 Stunden bis 15 Minuten vor Einstieg verhindert 30 Verlusttrades im Wert von 667,65 USDT. Er streicht zugleich 25 Gewinner mit 889,45 USDT. Nettoeffekt −221,80. Die Jahresdifferenzen betragen +11,61, +38,57, −370,09 und +98,11 von 2023 bis November 2026. Das Vorzeichen hängt von 2025 ab. Die Umsatzdifferenz ist eine Beobachtung, keine geprüfte Eintrittsregel.

## M15.47 · Alter und Richtung

[120 Kontoläufe](age_runs.csv) · [Zusammenfassung und Intervalle](age_summary.csv) · [Jahre](age_years.csv) · [Lücken](age_gaps.csv). Die Hauptanalyse verwendet die 507 Binance-USD-M-Kontrakte mit vollständigen Daten an allen fünf Tagen. Je Alter und Richtung ein eigenes Konto ohne Schwächefilter. D0 ist der erste archivierte Handelstag des Kontrakts. Die vier Plätze führen auch bei gleichem Universum zu unterschiedlichen Ausführungen. Beträge in USDT nach Kosten und Funding.

| Tag | Shorts | Short netto | Long netto | Short ohne 2025 | Short ohne beste 5 | Short Gesamtstress |
|---|---:|---:|---:|---:|---:|---:|
|7|468|2.051,75|−1.145,06|415,05|626,24|−744,25|
|14|474|934,52|−2.710,40|−203,73|224,14|−1.025,75|
|30|463|1.470,64|−994,30|685,07|388,53|−252,17|
|60|451|97,92|−1.235,99|−704,10|−775,09|−1.414,93|
|90|455|74,78|−295,86|−147,95|−800,18|−995,36|

2025 trägt 1.636,70 USDT zum D7-Short bei, rund 80 %. Die Differenz D7 minus D30 beträgt +2,22 je Kalenderwoche, mit korrigiertem Intervall von −9,13 bis +13,51. Die Kalenderblöcke erfassen keine vollständige Abhängigkeit weit auseinanderliegender Trades desselben Coins.

**Stichprobeneffekt.** Die gemeinsame Historie verlangt zukünftige Datenverfügbarkeit und ist deshalb rückblickend selektiert. Bei allen verfügbaren D7-Fällen ergibt Long +1.181,96 statt −1.145,06. Allein COAI steuert +2.110,99 bei. Ohne diesen Trade verbleiben rechnerisch −929,03 ohne Nachbelegung. COAI fehlt in der Schnittmenge wegen einer Fundinglücke an D60. Auch das breitere Universum verlangt vollständige Daten bis zum Ausstieg. 51 Funding- und 26 Kurslücken sind ausgewiesen.

[Gemeinsame Shorts](ledger_matched_short.csv) · [Gemeinsame Longs](ledger_matched_long.csv) · [Alle Shorts](ledger_all_short.csv) · [Alle Longs](ledger_all_long.csv). Leere Zellen bedeuten keinen ausgeführten Trade.

## M15.48 · Kursweg als Näherung

[Gemeinsame Fälle](bands_matched.csv) · [Alle verfügbaren Fälle](bands_all.csv). Open D1 bis Open am Vortag. Klassen 0 bis 3 entsprechen unter −50 %, −50 % bis unter 0 %, 0 % bis unter +50 % und ab +50 %. Für D30 liegen die mittleren Short-Ergebnisse vor Platzbegrenzung bei +3,63, +4,64, −1,04 und +0,83 je 250 USDT. Bei D7 verliert die stärkste Absturzgruppe im Mittel 8,68, umfasst jedoch nur zehn Fälle. Kurse allein belegen keine fundamentale Überbewertung. Claude lieferte eine unabhängige Kontrolle der Klassengrenzen.

## M15.49 und M15.50 · Vergleichbare OKX-Konten

[Rangliste mit getrennten Rängen](okx_ranking.csv) · [42 Läufe](okx_runs.csv). Alle Regeln beginnen mit D29 unter D1. Zusatzfilter verwenden den bedingten Ausstieg nur bei unterschiedlichen Starttagen. BTC aufwärts bedeutet mehr als +5 % zwischen dem Open 31 Tage und einen Tag vor dem Einstieg. Der BTC-Filter schließt diese Phase aus.

| Regel | Trades | Netto | Max. Rückgang | Gesamtstress |
|---|---:|---:|---:|---:|
| Bedingter Ausstieg |112|738,57|4,15 %|−303,48|
| Jede Warnung |112|726,81|4,39 %|−337,92|
| Nur Binance zuerst |112|689,23|5,48 %|−334,02|
| Zusätzlich OI steigt |57|516,77|5,31 %|−65,84|
| Bis Stopp oder Ablauf halten |112|506,01|7,30 %|−351,96|
| Zusätzlich BTC-Filter |76|453,11|4,62 %|−205,71|
| Beide Zusatzfilter |41|241,47|6,20 %|−65,98|

Die OI-Variante verliert am wenigsten im Stress, bei fast halbierter Handelszahl. Das 95%-Intervall der wöchentlichen Nettodifferenz zur Referenz reicht von −3,31 bis +1,10. Kein OKX-Konto bleibt ohne die fünf besten Wochen positiv. Die Binance-Konten verwenden andere Kontrakte und Ausführungspreise und erhalten eine eigene Auswertung.

### Was von der ersten Hälfte bleibt

- [01–05](../m1505/README.md) und [06–10](../m1510/README.md) zeigten die Abhängigkeit von Startdaten, Buchnachweis und Jahr. Die unabhängige Bestätigung fehlt.
- [11–15](../m1515/README.md) und [16–20](../m1520/README.md) begründeten den Schwächefilter und dokumentierten die hohe Konzentration. Zusätzliche relative Schwäche gegenüber BTC und ETH half kaum.
- [21–25](../m1525/README.md) und [26–30](../m1530/README.md) zeigten, dass der OI-Effekt von der Teilgruppe abhängt. Die Warnung senkte den Rückgang in beiden Gruppen.
- [31–35](../m1535/README.md) und [36–40](../m1540/README.md) lieferten keine Grundlage für automatische Long-Umkehr oder Wiedereinstieg. Der Vorteil der Listingsteuerung gegenüber jeder Warnung blieb unsicher.
- [41–45](../m1545/README.md) bestätigten Preisbewegungen häufiger als frühzeitige Erkennung. Die volatilitätsabhängige Größe verbesserte die Wirtschaftlichkeit nicht.

### Methode und Nachbau

5.000 USDT, vier Plätze à 250 nach Umsatz D−6 bis D−2, 120 Stunden oder 10 % Nettostopp mit Gap-Risiko. Stundenbewertung und Funding ab Einstieg exklusiv bis Ausstieg inklusiv nach M15.20. Binance zum Stundenopen, OKX historisch modellierter Verkauf ins Buch. 7 Basispunkte je Seite inklusive modellierter Slippage. Gesamtstress ohne Einstiege 2025, 14 Basispunkte je Seite plus 50 Basispunkte gegen den Stopp, danach Abzug der fünf besten positiven UTC-Einstiegswochen ohne Nachbelegung. 5.000 gepaarte zirkuläre Vierwochenblöcke inklusive Leerwochen, Seed 1520. Für acht Altersvergleiche je 99,375 % nach Bonferroni. Historische Forschung auf wiederverwendeten Daten bis 30.11.2026.

Python mit pandas und NumPy. In einem separaten Ordner mit jobs.csv die Datei fetch50.py mit Index 0 bis 7 ausführen und die acht Stundenarchive gegen archive.sha256 prüfen. Die übrigen Archive stammen aus M14.85, M14.90 und M15.30. Aus scripts/m1550 ausführen.

    python ages.py .. ../raw85 ../raw90 ../raw1550
    python okx.py .. ../raw1510 ../raw1530
    python -m unittest discover
