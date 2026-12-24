# M14.46–50 · Lassen sich gute und schlechte Wochen vorab trennen?

Vorabplan #2432, Gegenrechnung #2433, Ausgangsmodell #2431. Ausschließlich historische Long-Simulation, keine Freigabe. Ende November 2026, 2027 bleibt gesperrt. Die historische Entwicklung der Basis war bekannt.

## Urteil

Rot zu meiden verbessert das Nettoergebnis im ursprünglichen Korb um 220,94 USDT, verschlechtert es im zweiten um 292,43. Im ersten liegen alle fünf besten Wochen außerhalb von Rot, im zweiten nur vier. Bei ausschließlichem Handel in Grün bleiben zwei bzw. drei der fünf besten Wochen. Die Trefferquote für Gewinnwochen bei Grün (34,7 bzw. 33,8 Prozent aller grünen Wochen) liegt sogar unter deren unbedingtem Anteil (74/206 und 72/206). Die Ampel trennt Gewinner und Verlierer nicht zuverlässig.

## Reproduktion

Archive und Entscheidungen wie in ../m1445/README.md. Python 3.11+, Ausführung in diesem Verzeichnis.

    python replay50.py ../m1440/raw ../m1415/raw ../m1440/separate/raw
    python review50.py
    python paired.py
    python -m unittest discover
    python -m unittest discover -s check1450

- M14.46/47 · weekly.csv enthält die 206 ISO-Einstiegswochen UTC je Korb vom 1. Januar 2023 bis 30. November 2026 einschließlich zweier Randwochen. 2022-52 enthält nur den 1. Januar im Test. Jeden Montag gelten die letzten zwei Sonntagsschlüsse im Abstand von sieben Tagen. BTC gestiegen und mindestens die Hälfte der an beiden Stichtagen verfügbaren Altcoins gestiegen bedeutet Grün. BTC unverändert oder gefallen und weniger als die Hälfte gestiegen bedeutet Rot. Sonst neutral. Die Ausgabe verwendet nur die jeweils zugehörige Wochenentscheidung. Keine nachträgliche Änderung einer offenen Position.
- phases.csv misst relativ zu pause7. precision ist der Anteil Gewinnwochen unter grünen bzw. Verlustwochen unter roten Wochen einschließlich Nullwochen im Nenner. recall misst die Abdeckung aller Gewinn- bzw. Verlustwochen. top5 zählt die fünf ertragreichsten Wochen der Basis nach Phase. green handelt nur bei Grün, avoid lässt Rot aus. Beide wenden die statistische Pause und das Konfliktveto weiterhin an. Die getrennte Kontoführung kann über Kapitalgrenzen spätere Beträge verändern. Die Basis stimmt für alle Wochen bei beiden Kostensätzen mit #2431 überein.
- M14.48 · EMA20/50 aufwärts und Schluss über dem Hoch der 20 vorangegangenen Kerzen sind eigenständige Long-Einstiege ohne weitere Filter. EMA startet mit dem Schlusskurs der ersten 15-Minuten-Kerze jedes Monats. Einstieg frühestens am nächsten Open, ab Index 97, 32 Kerzen Mindestabstand je Coin und Regel. Identischer 4h/8h-Ausstieg wie Meridian. Bei 7 bp entstehen je Korb 4.024 bis 5.848 Referenztrades, gegenüber 394 bzw. 851 bei pause. Die sehr hohen Verluste betreffen diese kurzfristigen Varianten mit diesem Ausstieg. Kein Urteil über langfristige Trendfolge.
- M14.49 · results.csv enthält bei 7 und 14 Basispunkten Ausführungskosten je Seite inklusive separat verrechnetem Funding die Nettosumme und maximale Rückgänge bei 15-Minuten-Bewertung. ex5trades und ex5weeks ziehen die jeweiligen fünf besten Beiträge separat ab, ohne Ersatzgeschäfte oder Umschichtung. top5_share misst den Anteil der fünf besten Wochen an der Summe positiver Wochen. Keine Variante bleibt ohne die fünf besten Wochen positiv. Die Basis bleibt bei normalen Kosten ohne die fünf besten Einzeltrades knapp positiv, bei doppelten Kosten in diesem Szenario in beiden Körben negativ.
- M14.50 · 5.000 USDT je Konto, 1.000 Reserve, vier Plätze mit maximal je 1.000, Korrelationsgrenze 0,8. old umfasst zwölf Coins, new sechs gemäß M14.40. Kapitalmangel verkleinert Orders. normalized ist Nettosumme mal 50 geteilt durch die Stichprobenstandardabweichung der wöchentlichen USDT-Beiträge. Dies vereinheitlicht die Schwankung rechnerisch auf 1 Prozent des Startkapitals. Keine Gleichheit von Extremrisiko, Drawdown oder tatsächlicher Exposition. Die Skalierung ist ex post und kein handelbarer Kontoverlauf.

Nachträgliche Sensitivität in paired.csv mit 10.000 gepaarten Ziehungen zirkulärer Vierwochenblöcke (Seed 2432). Das 5. und 95. Perzentil der aufsummierten Differenzen zu pause7 umfassen bei beiden Filtern in beiden Körben null. Keine Neuberechnung von Kontopfaden. Vorbekannte Ergebnisse, Auswahl der Coins, rückblickender Ausschluss unvollständiger Monatsarchive, fehlende Orderbuchtiefe und Monatsgrenzen begrenzen die Aussagekraft.
