# LF01–20 · Reagieren Altcoins verzögert auf BTC-Liquidationskaskaden?

**Für diesen Horizont zurückstellen.** Aus 4,95 Basispunkten vor Kosten werden −17,06 bp nach Kosten. Die Umkehr auf denselben Coins verliert im Mittel 26,95 bp. Geringe Bruttobewegung und der Vergleich zur ungefilterten Gruppe sprechen gegen einen eigenständigen Einstieg.

## LF01–10 · Meldungen und Positionsabbau

| ID | Prüfung | Ergebnis |
|---|---|---|
| LF01 | Zeitfenster | 35 Monatserste mit je 24 Stunden, Jänner 2024 bis November 2026 |
| LF02 | Quelle | 35 Tardis-Tagesarchive mit identischen Prüfsummen zu BTC110 |
| LF03 | Zeitabgleich | 12.161 BTC-Meldungen mit Börsenzeit und Empfang in derselben ersten Viertelstunde |
| LF04 | Dominanz | 751 Fenster mit eindeutiger Seite nach gemeldetem Nominal, 89 neutral |
| LF05 | Cluster | 481 mit mindestens drei unterschiedlichen Sekunden der dominanten Seite innerhalb von 60 s |
| LF06 | Gegenrechnung | Richtung und Meldungsanzahl aller 840 Fenster mit BTC140 abgeglichen |
| LF07 | BTC Open Interest | 236 Cluster mit fallendem OI, 245 mit stabilem oder steigendem OI |
| LF08 | Bewegung | Bei OI-Abbau im Mittel +22,63 bp mit dem Impuls bis :15, weitere +4,60 bp von :20 bis :55 |
| LF09 | Kontrollgruppe | Bei Cluster ohne OI-Abbau zunächst +15,71 bp und später −1,37 bp |
| LF10 | Verzögerung | In 185 der 236 Cluster mit OI-Abbau qualifizierte sich mindestens ein Altcoin |

Gemeldete Liquidationsorders können gebündelt oder unvollständig sein. Ein Cluster ist ein zeitlicher Näherungswert. Sinkendes OI von :05 bis :15 wird als Positionsabbau gewertet. Eine Zwangsliquidation als Ursache jeder einzelnen Preisbewegung lässt sich daraus nicht ableiten. Gegenüber Guide20 wird hier ein anderer Horizont und ein anderer Marktimpuls getestet. Die Untersuchung umfasst nur Monatserste.

## LF11–19 · Durchschnittliche Basispunkte je Korb

Positive Richtung bei dominanten Käufen, negative bei Verkäufen. Ein Altcoin kommt infrage, wenn seine gerichtete Rendite von :00 bis :15 mindestens null und kleiner als die gerichtete BTC-Rendite ist. Bei negativem BTC-Impuls in Meldungsrichtung entsteht folglich kein Korb. 19 Altcoins aus Guide20, gleichgewichtet je Termin, ohne Auswahl nach späterer Rendite. Modelliertes Open :20 bis :55. Basis 11 bp, Stress 22 bp je Seite einschließlich Slippage. Kein Fundingzeitpunkt dazwischen. Die Spalte Alle verwendet alle 19 Altcoins an denselben Terminen. Letzte Spalte ohne den UTC-Tag mit der größten Summe der Nettoergebnisse.

| ID und Auswahl | Körbe | Tage | Brutto | Netto | Stress | Gegenrichtung | Gegenstress | Alle netto | Netto ohne besten Tag |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LF11 Cluster, OI fällt | 185 | 35 | 4,95 | −17,06 | −39,06 | −26,95 | −48,95 | −17,38 | −18,41 |
| LF12 Cluster, OI fällt nicht | 173 | 34 | −0,78 | −22,78 | −44,78 | −21,22 | −43,22 | −25,99 | −24,45 |
| LF13 Ohne Cluster, OI fällt | 63 | 30 | −0,77 | −22,79 | −44,80 | −21,24 | −43,25 | −25,85 | −26,07 |
| LF14 Ohne Cluster, OI fällt nicht | 82 | 28 | −1,07 | −23,06 | −45,05 | −20,92 | −42,91 | −23,73 | −25,38 |
| LF15 LF11 Kaufimpuls | 89 | 32 | 8,37 | −13,64 | −35,65 | −30,38 | −52,39 | −14,46 | −14,96 |
| LF16 LF11 Verkaufsimpuls | 96 | 32 | 1,78 | −20,22 | −42,22 | −23,77 | −45,77 | −20,08 | −22,07 |
| LF17 LF11 2024 | 57 | 12 | 18,80 | −3,20 | −25,20 | −40,80 | −62,81 | −0,99 | −5,81 |
| LF18 LF11 2025 | 62 | 12 | 3,74 | −18,26 | −40,26 | −25,74 | −47,74 | −17,93 | −21,92 |
| LF19 LF11 2026 | 66 | 11 | −5,88 | −27,89 | −49,90 | −16,13 | −38,13 | −31,02 | −28,05 |

## LF20 · Abhängigkeit und Entscheidung

Die 999 einzelnen Positionen in LF11 gehören zu 185 Terminen an 35 Tagen. 56 Körbe und fünf Tage waren positiv. Bei gleichem Gewicht je Tag beträgt der Durchschnitt −18,04 bp. Der nachträgliche Bootstrap mit 10.000 Ziehungen ganzer Tage ergibt für den korbgewichteten Mittelwert einen zentralen 95-%-Bereich von −23,75 bis −10,39 bp. Gegen alle 19 Altcoins beträgt der Unterschied +0,32 bp mit einem Bereich von −3,48 bis +4,41 bp. Das ist keine unabhängige Bestätigung. Das Verfahren bildet die Auswahl nur von Monatsersten und Regimewechsel nicht ab. Keine Parameterwahl, kein Bot.
