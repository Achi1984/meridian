# BTC41–50 · Wann liefert Bitcoin handelbare Information?

[Auftrag #3534](https://github.com/Achi1984/meridian/issues/3534) · 1. Januar 2027 · Kein neuer Backtest. Die vorhandenen Befunde reichen für eine Handelsfreigabe nicht aus. Die aussichtsreichste offene Frage ist, ob der BTC-Orderflow über die bereits sichtbare Information des Altcoins hinaus eine spätere ausführbare Preisänderung erklärt.

## BTC41–44 · Was bewegt sich wann?

| Frage | Befund | Konsequenz für Meridian |
|---|---|---|
| BTC41 · Folgt der Altcoin zeitversetzt? | Ein [Beitrag auf r/algotrading](https://www.reddit.com/r/algotrading/comments/tin44v) formuliert genau diese Vermutung und weist auf fehlende Daten hin. | Als Hypothese aufnehmen. Ein hoher Gleichlauf kann bereits vollständig im Einstiegspreis stecken. |
| BTC42 · Wie lang ist der Vorlauf? | [Sifat et al.](https://research.monash.edu/en/publications/lead-lag-relationship-between-bitcoin-and-ethereum-evidence-from-/) sehen für BTC und ETH auf Stunden- und Tagesbasis wenig Spielraum für eine Ausnutzung. | Eigene Richtung und Gegenrichtung messen. Der ETH-Befund ist kein Test von ALGO. |
| BTC43 · Welcher Markt führt? | [Fragmentation, Price Formation, and Cross-Impact in Bitcoin Markets](https://arxiv.org/abs/2108.09750) untersucht verschiedene BTC-Märkte auf Subsekundenebene und berücksichtigt Kosten. | Ein Vorlauf zwischen BTC-Börsen kann durch den Datenempfang verschwinden. Daraus folgt kein minutenlanger BTC-Altcoin-Vorlauf. |
| BTC44 · Welche Zeitskala stützen unsere Daten? | 2025 lag die gleichzeitige Korrelation der sechs Altcoins bei 5 Minuten zwischen 0,674 und 0,789. Die größte absolute Korrelation mit dem Folgeintervall lag bei 0,0417. Bei 15 und 60 Minuten waren es 0,0122 und 0,0112. | [Messwerte](lead.csv) sind deskriptiv. Es wurde weder ein signifikanter Effekt noch die Abwesenheit sämtlicher nichtlinearer Effekte belegt. |

## BTC45–48 · Welche Daten fehlen?

- **BTC45 · Liquidität.** Sieben von acht Geschäften in der [separaten Januarprobe 2024](https://github.com/Achi1984/meridian/blob/345b23ebc86cc9edfd7ab26709018b514d2cd6ec/research/qt181-200/quotes.md) hatten beidseitig genügend sichtbare Menge. Der achte Fall war im Minutenmodell negativ. Sein Ausschluss begünstigt das Ergebnis. Preis, Menge, Empfangszeit und Folgebuch müssen zusammenpassen.
- **BTC46 · Orderflow.** [Cont, Kukanov und Stoikov](https://arxiv.org/abs/1011.6402) zeigen für US-Aktien einen Zusammenhang von Änderungen des Angebots und der Nachfrage am besten Geld- und Briefkurs mit gleichzeitigen Kursänderungen. Die Tiefe beeinflusst die Preiswirkung. Diese Messung verlangt Ereignisse einschließlich Stornierungen. Ein einzelnes Buchfoto liefert nur den Zustand.
- **BTC47 · Gegenprobe.** Eine [Bitcoin-Studie zu Preissprüngen](https://arxiv.org/abs/1704.08175) verbindet aggressiven Handel und Spread mit Sprungereignissen. Ein Sprung kann die Richtung und Kosten zugleich ändern. Die [Diskussion auf Quant Stack Exchange](https://quant.stackexchange.com/questions/63838/predicting-price-direction-from-order-flow-at-high-frequency) zeigt die Vielzahl möglicher Merkmale. Vorab nur eines festlegen, damit die Auswahl den Test nicht entwertet.
- **BTC48 · Relative Stärke.** [Liu, Tsyvinski und Wu](https://www.nber.org/papers/w25882) untersuchen Markt-, Größen- und Momentumfaktoren. [Cryptocurrency anomalies and economic constraints](https://ideas.repec.org/a/eee/finana/v94y2024ics1057521924001509.html) betont Kosten und den Anteil von Shorts. Einen Coins-Querschnitt auf unsere 72-Stunden-Regel zu übertragen wäre ungesichert. Im [eigenen Vergleich](baskets.csv) verloren sowohl starke als auch nachlaufende Körbe bei allen neun Kombinationen. Die Termine sind identisch und liefern keine neun unabhängigen Tests.

## BTC49 · Replikation

[Periodenvergleich](periods.csv) · Selbst bei gleichzeitig positiver 30-Tage-BTC-Rendite und BTC-Freigabe lag die durchschnittliche Nettorendite pro ALGO-Geschäft in den drei zusätzlichen Zeiträumen unter null. 2022 waren es −87,67, 2023 −25,65 und 2025 −27,73 Basispunkte. Das ist eine nachträgliche Beschreibung. Im Verzeichnis research/btc41-50 prüft `python evidence.py` mit pandas die Prüfsummen von vier bestehenden Tabellen und erzeugt die drei Auszüge.

## BTC50 · Vorschlag für eine künftige Prüfung

Vor der ersten Beobachtung Code, UTC-Start und Ende festhalten. Ein Markt, ein Zeitfenster und eine Zielgröße. Für 90 aufeinanderfolgende Tage auf demselben Handelsplatz BTC und ALGO mit lokalen Empfangszeiten, Sequenznummern und Buchereignissen passiv erfassen. Zunächst 30 Tage für den Modellfit, danach 60 unangetastete Tage. Fehlende Sequenzen markieren und die Daten bis zur vollständigen Synchronisation sperren. Laufzeit über die Fit-Grenze entfernen.

Pro voller Minute einmal prüfen. Basis ist der ALGO-Orderflow der vorigen Minute am besten Geld- und Briefkurs. Das zweite lineare Modell erhält als einziges weiteres Merkmal den gleich berechneten BTC-Orderflow. Je Markt die vorzeichenbehaftete Mengenänderung am besten Preis durch die mittlere sichtbare Tiefe teilen. Bei Preiswechseln zählt die neu eingestellte oder verschwundene beste Stufe. Alle Eingänge müssen zum Entscheidungszeitpunkt lokal vorliegen. Beide Modelle im Test eingefroren lassen.

Primärgröße ist die Änderung des mittleren quadrierten Prognosefehlers für den Nettoertrag eines hypothetischen ALGO-Kaufs über 1.000 USDT mit Verkauf nach einer Minute. Das erste vollständige Buch nach gemessener Systemlatenz verwenden, beide Seiten über die nötigen Stufen ausführen, gültige Gebühren und Funding einrechnen. Spread wird bereits über die Buchpreise erfasst. Unzureichende Menge und Datenlücken separat zählen. Neben der Gegenrichtung einen negativen Kontrolllauf mit um einen Tag verschobenem BTC-Merkmal berichten. Tagesblöcke gemeinsam resampeln. Wenn das 95-%-Intervall der Fehlerverbesserung null einschließt, bleibt der Zusatznutzen offen. Auch bessere Prognosen allein rechtfertigen keine Order. Kein Sammler gestartet.
