# M19.208 und M19.209 · Gemeinsame Gewinnwochen

**Der gleichgewichtete Korb bleibt ohne seine fünf besten Einzelgeschäfte positiv. Ohne die fünf besten Einstiegs- oder Verkaufswochen verliert er in beiden Zeiträumen bei beiden Kostenstufen.** Im jüngeren Lauf zu 14 Basispunkten sind in den fünf stärksten Einstiegswochen 28 von 29 aktiven Coin-Wochen profitabel. Das spricht für zeitlich gebündelte Gewinne. Eine gemeinsame Ursache lässt sich daraus allein nicht ableiten.

[Alle 28 Ergebnisse](clusters210.csv) in USDT bei 1.000 USDT Startkapital. Früh vom 29.01.2022 bis Ende 2023, später vom 29.01.2024 bis einschließlich 30.11.2026. Kosten je Seite. Der Drawdown erfasst realisierte Ergebnisse, keine offenen Verluste.

| Korb | bp | Netto | Ohne besten Trade | Ohne 5 beste Trades | Ohne 5 Einstiegswochen | Ohne 5 Verkaufswochen | Drawdown |
|---|---:|---:|---:|---:|---:|---:|---:|
| Früh | 7 | 286,10 | 231,09 | 116,98 | −105,18 | −11,45 | 8,73 % |
| Früh | 14 | 255,97 | 201,17 | 88,11 | −132,53 | −38,77 | 9,28 % |
| Später | 7 | 518,10 | 446,94 | 255,02 | −140,99 | −25,61 | 7,59 % |
| Später | 14 | 460,06 | 389,48 | 212,52 | −180,27 | −80,78 | 8,52 % |

## DOGE und SOL bei 14 Basispunkten

Jede Zeile zeigt ein einzelnes Konto. „Gemeinsam“ entfernt auf jedem Konto dieselben fünf stärksten Wochen des Korbs. „Eigene“ bestimmt die Wochen je Konto neu. Die beiden Coins fielen bereits in M19.205 auf. Ihre Einzelwerte sind keine unabhängige Bestätigung.

| Konto | Netto | Eigene Einstiege | Gemeinsame Einstiege | Eigene Verkäufe | Gemeinsame Verkäufe |
|---|---:|---:|---:|---:|---:|
| DOGE früh | 145,50 | −329,27 | −78,44 | −330,15 | −232,82 |
| DOGE später | 955,83 | 29,14 | 110,54 | 88,11 | 383,48 |
| SOL früh | 689,86 | 7,85 | 217,67 | 71,54 | 411,62 |
| SOL später | 405,16 | −225,98 | −112,22 | −217,60 | 23,11 |

Vier der fünf besten jüngeren DOGE-Einstiegswochen fallen mit denen des Korbs zusammen. Bei SOL sind es in beiden Zeiträumen zwei. Die frühe DOGE-Bilanz kippt bereits ohne das beste Einzelgeschäft auf −4,44 USDT.

## Reproduktion

`python clusters210.py` und `python -m unittest test_clusters210` verwenden ausschließlich die sechs veröffentlichten Handelslisten aus M19.205 und [spot205.csv](spot205.csv). Alle 24 Einzelläufe mit ATR und Pause werden auf Zahl der Trades und Verkaufswochen, Netto, Rest ohne fünf Verkaufswochen und realisierten Drawdown geprüft. Rundungstoleranz entsprechend den auf sechs Nachkommastellen veröffentlichten Einzelgewinnen.

Der Korb summiert jeweils ein Sechstel der sechs Konten ohne Umschichtung. Ein einzelner Trade bleibt auch bei zeitgleichem Verkauf anderer Coins ein eigener Trade. Der Drawdown fasst zeitgleiche Verkäufe zusammen. Pro ISO-Woche UTC zählt das gesamte Netto der darin eröffneten bzw. geschlossenen Trades. Die fünf höchsten Summen werden nachträglich entfernt, bei Gleichstand die frühere Woche zuerst. Losgrößen und Folgegeschäfte bleiben unverändert. Es gibt keine neue Simulation oder Auswahl von Parametern.

In der CSV nennen `shared_entry` und `shared_exit` die gemeinsamen Wochen nach absteigendem Korbgewinn. In derselben Reihenfolge zählen `active_*` die vertretenen Coins und `positive_*` die Coins mit positivem Wochennetto. `overlap_*` zählt die Überschneidung der eigenen mit den gemeinsamen fünf Wochen.
