# BTC271–280 · Schwäche nach einem Anstieg

Vorab #3806 auf #3790. Historische Prüfung. Die fünf zusätzlichen ALGO-Long-Signale liegen sämtlich im Dezember 2024. Das ist nur eine einzelne Marktphase. Für den Übertrag sind 26 Long-Signale aus acht Märkten verfügbar. Eine gemeinsame Marktbewegung kann mehrere gleichzeitig betreffen.

## BTC271–273 · Kalender und Integrität

ALGO 2022–26, SOL LINK AVAX NEAR DOT ADA XLM XRP Januar bis November 2026, UTC. Binance USD-M. Monatsarchive, für Dezember 2026 Tageskerzenarchive in 1m, 15m und 1d sowie monatliches Funding. 528 SHA-256-Pins einschließlich Vorlauf. Vollständige Zeitachsen und Fundingintervalle werden geprüft. Die letzten zehn 15-Minuten-Zeitpunkte am Jahres- bzw. Stichprobenende bleiben wie in BTC190 ausgenommen. Im Dezember endet der Vergleich daher an einem anderen Rand als früher. Die 41 alten ALGO-Long-Zeiten werden in QT680 separat abgeglichen.

## BTC274–276 · Signal und Marktphase

Je Richtung reserviert schon der Rohtrigger 120 Minuten. Long erfordert Hoch der letzten abgeschlossenen 15 Minuten mindestens 102 % des Stundenopens, rote Kerze, Schluss höchstens 99,5 % des Hochs, Volumen mindestens 1,5-mal Median der 96 vorherigen Kerzen. Short entsprechend Tief höchstens 98 %, grün, Schluss mindestens 100,5 % des Tiefs. BTC-Tagesopen strikt vor Signal über SMA200 inklusive dieses Opens und letzter Ausbruch des Opens über die vorherigen 20 Opens. Short unter oder gleich SMA und unterer Ausbruch. Zustand ab Dezember des Vorjahres fortgeschrieben. Einstieg eine Minute nach Signal. Keine Position aus dem Vorjahr übernommen.

## BTC277–280 · Übertrag und Vorwärtsprotokoll

signals.csv umfasst auch verworfene Kandidaten nach BTC-Filter. Beta mit Achsenabschnitt auf den 96 Viertelstundenrenditen vor der Signalstunde. Von der einfachen Stundenrendite des Coins wird Beta mal BTC-Stundenrendite abgezogen. Nur negative Differenz Long bzw. positive Short. Alle Residuen gegen Copilot #3810 bei c8731b22e74a2b09d2fd4e64a801745967c98966 mit absoluter Toleranz 1e-10 geprüft.

Ab 2. Januar 2027 UTC bis einschließlich 31. März dieselben Regeln für alle neun Coins, Vorlauf Dezember 2026 und BTC-Historie, Start ohne Position. Primär ALGO Long netto nach doppelten Kosten. Sekundär gleich gewichtete Märkte, Spiegelstrategie separat. Auch Nichtausführungen protokollieren. Kein Marktwechsel, kein Nachjustieren oder vorzeitiges Beenden nach Ergebnissen. Bei Archivlücken Bewertung aussetzen. Erst nach vollständigem Quartal auswerten. Kein Dienst gestartet.

## Reproduktion

Vom Repository-Stamm mit Python 3.12, pandas 2.2.3, numpy 2.3.5 und curl. Datenbezug über ../btc171-180/sources.py mit lokalem Cache. Ausführen in einem sauberen Arbeitsbaum.

    cd research/btc271-280
    python frozen280.py
    python -m unittest
    git diff --exit-code -- signals.csv pins.txt
