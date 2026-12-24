# M15.16–20 · Was trägt den Gewinn am Tag 30?

**Kein neuer Vorwärtstest.** Der BTC/ETH-Filter verliert den profitablen KAITO-Trade. Der verbleibende Gewinn hängt weiter von einzelnen Wochen ab. [Vorabplan #2474](https://github.com/Achi1984/meridian/issues/2474) · [Claude-Kontrollrechnung #2475](https://github.com/Achi1984/meridian/issues/2475). Stand 24.12.2026. Nur historische Simulation bis November 2026. 2027 bleibt gesperrt.

## M15.16 · Wochen nach Einstieg, Montag UTC

[Alle 41 aktiven Wochen](weeks.csv) des Referenzkontos aus [M15.12](../m1515/README.md). Beträge in USDT. Die Spalten Markt und Rest ergeben den Kursbeitrag. Kosten werden abgezogen.

| Gruppe | Trades | Kurs | davon Markt | Rest | Funding | Kosten | Netto |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fünf beste |8|463,03|140,15|322,88|−6,81|2,48|453,75|
| 15 übrige positive |17|435,35|11,12|424,23|−15,79|5,65|413,92|
| 21 negative |22|−436,54|−112,91|−323,63|1,52|8,01|−443,03|

In allen fünf Spitzenwochen fiel der gleich gewichtete BTC/ETH-Korb im Mittel über die jeweiligen Trades. Er erklärt rechnerisch rund 30 % des Kursgewinns dieser Gruppe bei gleicher nominaler Shortposition. Rest enthält auch unterschiedliche Marktsensitivität und Ausführung. Vergleich anhand der Binance-Stundenopens bis zur Ausstiegsstunde, ohne Kosten, ohne intrastündliche Bewegung beim Stopp. Nachträgliche Zerlegung ohne Kausalaussage. Größte Woche ab 27.10.2025 mit XAN, EDEN und 2Z (+135,44).

## M15.17 · Was vor dem Einstieg sichtbar war

[Mediane und verfügbare Fälle](profiles.csv) · [Einzelwerte](features.csv). Sieben Trades ab 50 USDT netto gegenüber 23 Verlusttrades. Der Kurs seit D1 bis D29 fiel stärker (−65,50 % gegenüber −45,95 %), von D21 bis D29 war der Abstand kleiner (−12,36 % gegenüber −10,85 %). Tagesumsatz im Mittel der Tage 24–28 lag im Median bei 83,54 gegenüber 51,43 Mio. USDT, die kleinere Buchseite innerhalb 1 % bei 182.089 gegenüber 136.442. Open Interest am Vortag von 00:00 bis 23:45 UTC +1,19 % gegenüber −1,88 %. Letztes Funding in beiden Gruppen 0,005 %. Signaldaten von Binance, Ausführung über OKX. Keine aus diesen Gruppen abgeleiteten Grenzwerte.

## M15.18 · Relative Schwäche

Alle 47 fallenden Coins waren bereits schwächer als BTC. Zusätzliche Schwäche gegenüber ETH reduziert die Zahl auf 46. Netto +418,87 gegenüber +424,64, maximaler stündlicher Rückgang 3,91 % gegenüber 3,80 %. Nur eine abweichende Entscheidung erlaubt kaum Rückschlüsse auf künftige Fälle.

## M15.19 · Kontrollmodelle auf denselben 65 Terminen

Neutraler OKX-Eröffnungskurs für beide Seiten, da kein vergleichbarer Long-Buchpreis rekonstruiert wurde. Momentum folgt D9 bis D29, Ausbruch handelt D29 außerhalb des Kanals aus D9 bis D28. Bei Gleichstand kein Signal. [Seiten](sides.csv) · [Trades](trades.csv). Top 5 als Anteil an der Summe aller positiven Wochen.

| Regel | Short netto | Long netto | Gesamt | Top 5 | Ohne Top 5 |
|---|---:|---:|---:|---:|---:|
| D29 unter D1 |426,63|–|426,63|52,33 %|−28,35|
| Momentum |369,61|−208,62|160,98|54,52 %|−326,13|
| Ausbruch |−64,80|25,42|−39,37|100 %|−155,52|

Momentum minus Referenz bei der Konzentration +2,19 Prozentpunkte (95 % von −10,68 bis +14,55). Beim Ausbruch gibt es nur elf Trades und in 214 von 5.000 Stichproben keinen definierten Vergleich. Gleichartige Konzentration mit Momentum belegt keine Tragfähigkeit. Beide Modelle nutzen dieselbe Stichprobe und liefern keine externe Bestätigung.

## M15.20 · Entscheidung und Reproduktion

[48 Läufe](results.csv) · [Gepaarte Intervalle](comparisons.csv). 5.000 zirkuläre Vierwochen-Blockstichproben über 262 Kalenderwochen einschließlich Leer- und Randwochen, Seed 1520. Feste Kontobücher, keine Neubelegung. Beide Filter minus Referenz −0,022 USDT je Woche (95 % von −0,066 bis 0). Die Untergrenze verfehlt das Ziel über null. Ohne die fünf besten positiven Wochen bleiben −34,87 gegenüber −29,11. Ohne Einstiege 2025, mit 14 Basispunkten je Seite, zusätzlich 50 Basispunkten gegen die Position am Stopp und nach Abzug der fünf besten verbleibenden Wochen jeweils −100,34. Das Rückgangslimit von 20 % hält, der kombinierte Stress scheitert. Archivselektion, kleine Fallzahl und wiederholte Auswertung derselben Daten begrenzen die Aussagekraft.

Je Konto 5.000 USDT, vier Plätze à 250, 120 Stunden oder 10 % Nettostopp, regulär 7 Basispunkte je Seite inklusive modellierter Slippage. Lücken können den Verlust erhöhen. Starttag D0 ist der erste archivierte Binance-Handelstag, gleicher UTC-Tag bei OKX gemäß Vorstudie. Buchmodell mit historischem Bid und Funding wie M15.10, keine echten Fills.

Aus scripts/m1520 mit Python, NumPy und pandas ausführen. Die fünf Argumente bezeichnen days0–7.csv, ok0–7.jsonl aus M15.10, Binance-Futures-Monatsarchive BTCUSDT 15m 2023–24 und 2025–Nov 2026 sowie ETHUSDT 15m 2023–Nov 2026. Benötigt außerdem die benachbarten Studien M14.85, M15.05, M15.10 und M15.15.

    python run20.py .. ../raw1510 ../raw40 ../raw15 ../raw65
    python -m unittest discover
