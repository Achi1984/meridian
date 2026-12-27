# RE71–75 · Wie viel hängt an 2022?

[Vorabplan #2815](https://github.com/Achi1984/meridian/issues/2815) · [Daten und Annahmen](../re6670/README.md) · Stand 5c846a6. Isolierte Nachrechnung historischer Simulationen bis November 2026. Keine Freigabe.

## Ausbruch im Vergleich zum risikogewichteten ETF

Je 1.000 USD Startkapital. Positive Differenzen bedeuten Mehrgewinn. Basis und kombinierter Stress jeweils gegen die Referenz zum gleichen Kostensatz.

|ETF|Zeitraum|Basis USD|Startmonate mit Mehrheit|Schlechtestes Ergebnis nach Weglassen eines Jahres USD|Doppelte Kosten und ein Tag später USD|
|---|---|---:|---:|---:|---:|
|SPY|2015–19|+88,13|3/12|+16,49 ohne 2016|−6,21|
|SPY|2020–Nov. 2026|+113,01|1/12|−168,98 ohne 2022|−94,11|
|QQQ|2015–19|−233,20|0/12|−273,66 ohne 2018|−405,25|
|QQQ|2020–Nov. 2026|−99,66|1/12|−336,22 ohne 2022|+104,47|

Im späten SPY-Test reduzieren doppelte Gebühren den Nettogewinn um 85,71 USD und eine spätere Ausführung um 130,67 USD. Die Wechselwirkung beträgt +4,54 USD. Bei QQQ wirkt die Verzögerung je nach Periode entgegengesetzt. Daraus leiten wir keine neue Einstiegsregel ab.

Die Mischung aus 50 % Halten und 50 % Ausbruch gewinnt ab 2020 bei SPY in 12 und bei QQQ in 11 Startmonatsgruppen die Mehrheit. Bei beiden bleibt der Gesamtvorsprung nach jedem einzelnen Jahresabzug positiv. Die Referenz richtet sich nach dem reinen Ausbruch. Bei SPY beträgt die annualisierte Volatilität der Mischung 13,49 % gegenüber 11,55 %, bei QQQ 17,59 % gegenüber 14,67 %. Als nächster Test bietet sich eine eigene Risikoreferenz für die Mischung an.

## Reproduktion und Grenzen

Im Verzeichnis mit pandas und numpy via `python -m unittest -q`. Das erzeugt die vier Tabellen neu und prüft Jahresverkettung, Fenstergrenzen, Mehrerträge und Zerlegung. Keine neuen Kurse oder unabhängigen Testdaten.

- [Monate](months.csv) und [Übersicht](summary.csv) gruppieren bestehende zwölfmonatige Renditen nach Anfangsmonat. Vier bis sechs überschneidungsfreie Beobachtungen je Gruppe, Gruppen untereinander abhängig. Strikte Mehrheit, Median in Prozentpunkten. Keine Kontoneustarts.
- [Jahresabzüge](omit.csv) verketten verbleibende Jahresrenditen beider Konten. 2026 umfasst elf Monate. Positionen und Risikogewichte bleiben historisch, daher keine erneute Simulation ohne das betreffende Jahr.
- [Effekte](impact.csv) zerlegt den Nettogewinn in USD. Basis plus Kostenänderung plus Verzögerung plus Wechselwirkung ergibt den kombinierten Gewinn. Nur gap_both zieht den Vergleich ab. Die bisherigen Kriterien aus RE70 bleiben unverändert.
