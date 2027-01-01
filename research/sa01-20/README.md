# SA01–20 · 1. Jänner 2027

[Vorabplan #3446](https://github.com/Achi1984/meridian/issues/3446) · Isolierte Diagnose auf bereits verwendeten Daten. Keine Variantenwahl, keine Änderung an Paperbots, M19.183 oder iOS. RE134 ist der erste Kandidat für einen unabhängigen Vergleich. Für MT und ALGO fehlen entscheidende Ausführungsbelege.

## SA01–05 · MT

[Prüfer](sa_mt.py) und [Befund](mt_result.json). SA01 behält die früheste vorliegende Beobachtung je Tag und kennzeichnet spätere Änderungen separat. Drei Abrufe, 17 Kurventage, vier Änderungen, darunter zwei Vortage mit +33,25 und −7,12 bp vom Startkapital. Ein erster gespeicherter Wert kann vorläufig sein. SA02 fordert für jeden Markt einen bestätigten Tagesabschluss oder handelsfreien Tag. Keiner der drei Stände enthält diese Freigabedaten.

SA03 rechnet mit vorzeichenbehafteten Stückzahlen und Kontraktmultiplikator. Beim synthetischen Preis 10 → −5 → 10 mit zehn Einheiten verläuft das Konto 1.000 → 850 → 1.000. Das frühere Modell blieb im Gegenbeispiel bei 850. SA04 bewertet Alt- und Neuvertrag separat, berechnet Gebühren auf beiden Seiten des Wechsels und lässt die Position zwischen Trades im Gewicht schwanken. SA05 verlangt explizite Finanzierung, Gebühren, Stückzahlen und Rollpreise. Historischer korrigierter Nettogewinn bleibt unbekannt. Die alte Kurve lässt sich ohne zeitgenössische Einzelkontrakte und tatsächlich damals festgelegte Gewichte nicht reparieren. Keine Ersetzung historischer Werte.

## SA06–10 · ALGO 120

[Auswertung](algo_result.json) · SA06 vergleicht den Papierstand vom 01.01. um 08:45 UTC mit allen neun TS51-Abschlüssen. +68,42 USDT Modellnetto. SA07 misst 26,93 Minuten mediane Verzögerung bis zur Protokollierung. Sie ist nur eine Näherung für den Signalempfang. SA08–09 verlangen die erste nach Empfang angeforderte Buchprobe inklusive Börsenzeit und Antwort binnen 60 Sekunden, streng sortierte Seiten und genügend Tiefe für alle Kontrakte. Kein Ersatz durch ein späteres Buch. SA10 zieht in der Modellfunktion 7 bp pauschal je Seite und Funding einmal ab. Für keinen der 18 Handelsschritte liegen hier passende Buchdaten vor. Daher 0/9 auswertbare Paare und kein ausführbarer Nettowert.

**Separate Kapazitätsprobe.** Letztes QF71-Archiv nach Laufnummer aus [#3437](https://github.com/Achi1984/meridian/blob/3fe1c6115411fe4f7d5b46128c9000a3f9d6f29d/research/qf171/manifest.json), Lauf 53063575379, Artefakt 18372913920. SHA-256 7e969b0e6639226428d47af6e370601bc658de8c3b9f4e8c1cf2c84493213d88. [Extrakt](books.json) enthält je Zeile aus samples.jsonl die Zeiten request, received und asof sowie asks.levels und bids.levels aus obs/ALGO:book. 01.01. von 00:39 bis 01:53 UTC. Größe je Probe abgerundet aus 1.000 USDT am besten Ask und zehn ALGO je Kontrakt gemäß QF71. Der tatsächliche Kaufbetrag kann durch weitere Preisstufen abweichen. 75/75 beidseitig ausreichend. Sofortiger Kauf und Verkauf im gleichen Buch hätte im Median 6,24 bp Unterschied zwischen den mengengewichteten Kursen vor Gebühren. Das ist eine kurze Stichprobe ohne tatsächliche Fills. Diesen Unterschied nicht zusätzlich auf die Kostenpauschale aufschlagen.

## SA11–15 · RE134 gegen RE81

[Alle 24 Zeilen](re_result.csv) · SA11 nutzt zwei getrennte TS61-Fenster und die feste Referenz aus SPY, QQQ und GLD. SA12 schätzt an jedem Monatsende die Schwankung aus den letzten 63 Tagesrenditen einschließlich dieses Schlusses mit Stichprobenstandardabweichung mal √252. SA13 setzt am nächsten Schluss das Gewicht 5 % geteilt durch diese Schätzung, höchstens 100 %. Cash unverzinst, keine Kredite. SA14 lässt Anteile bis zum nächsten Termin driften. Auf jede Umschichtung einschließlich Ein- und Ausstieg fallen zusätzlich zu den jeweiligen TS61-Modellkosten 10 bzw. 25 bp an. Die beiden Verzögerungen betreffen die zugrunde liegenden Modellpfade. SA15 bewertet alle Fälle nach Aufwärmung, ohne erneute Auswahl.

| Basis, erste Ausführung | RE81 p.a. | RE134 p.a. | Rückgang RE81 | Rückgang RE134 |
|---|---:|---:|---:|---:|
| Mai 2015–Dez. 2019 | 6,17 % | 8,34 % | 6,95 % | 6,04 % |
| Mai 2020–Nov. 2026 | 6,21 % | 6,92 % | 7,92 % | 7,59 % |

RE134 liegt in 8/8 Fällen um 0,34 bis 2,18 Prozentpunkte p.a. vorn. In 7/8 ist der maximale Rückgang kleiner. Ausnahme im jüngeren Stressfall mit erster Ausführung 8,15 % gegen 8,00 %. Gleiches Risikoziel führt im jüngeren Basisfall zu 5,30 % bzw. 5,43 % realisierter Volatilität. Die acht Fälle teilen sich zwei Zeiträume. Die Referenz wird ebenfalls risikogesteuert. Dieser Test beantwortet keine Frage zur Überlegenheit gegenüber einem voll investierten passiven Depot. Er simuliert skalierte Modellkurven ohne Einzelfills.

## SA16–18 · Gemeinsame Verluste

SA16 teilt 1.000 USD einmalig zu gleichen Teilen zwischen den beiden normierten Modellpfaden. Keine spätere Übertragung. Im jüngeren Basisfall 1.519,84 USD Endwert, 6,57 % p.a., 7,15 % maximaler Rückgang. SA17 findet 679 gemeinsame Verlusttage in 1.653 Intervallen, Korrelation 0,911. Der Mix dämpft hier den Rückgang, ist aber keine verlässliche Gegenposition. SA18 zählt sechs Überschneidungen zwischen MT-Kurventagen und ALGO-Ausstiegstagen. RE134 endet vor dem Start beider Konten. Null gemeinsame Tage aller drei. Keine Addition von Abschlussgewinnen und Tagesrenditen. Für einen belastbaren Vergleich fehlen synchrone tägliche Depotwerte einschließlich offener Positionen.

## SA19 · Externe Recherche

[Bewertung aller sieben Screenshots](screenshots.md). Die BTC-Regel bleibt außerhalb der Weiterentwicklung. Die nachfolgenden Quellen geben Prüfmethoden vor, keine Meridian-Ergebniswerte.

* [CME](https://www.cmegroup.com/de/education/courses/introduction-to-futures/calculating-futures-contract-profit-or-loss.html) erläutert den Kontraktmultiplikator. [QuantConnect-Forum](https://www.quantconnect.com/forum/discussion/12644/continuous-futures-support) trennt Zuordnung und Preisskalierung fortlaufender Futures. Für MT muss der gewechselte Kontrakt explizit vorliegen.
* [Portfolio123-Forum](https://community.portfolio123.com/t/market-on-open-orders-and-slippage/57623/10) diskutiert Ausführung gegen Referenzpreise. [OKX](https://www.okx.com/docs-v5/en/) beschreibt die Orderbuchfelder. Für ALGO sind Buchpreise und bestätigte Ausführungen getrennt zu führen.
* [Cederburg et al. 2020](https://doi.org/10.1016/j.jfineco.2020.04.015) finden über 103 Aktienstrategien keine systematische Überlegenheit volatilitätsgesteuerter Portfolios. Deshalb bleibt die Bestätigung auf neuen Daten offen.

## SA20 · Unabhängige Prüfung und Wiederholung

In einer frischen Arbeitskopie mit den Git-Objekten aus [sa_inputs.sh](sa_inputs.sh), Python 3.11+, pandas und numpy im vorliegenden Ordner erst `sh sa_inputs.sh`, danach `sh reproduce.sh`. Hier wurden die GitHub-Eingaben einzeln geladen, alle acht Prüfsummen kontrolliert und reproduce.sh ausgeführt. 18 Tests bestanden. [Zweite Implementierung](verify_sa.py) bestätigt alle 24 Ergebniszeilen.

[Claude #3447](https://github.com/Achi1984/meridian/issues/3447), Lauf 53116453032, Artefakt 18391518581. Vier Tests auf der gelieferten Referenz bestanden. Zwei Kontrakte, Multiplikator zehn, Pfad 10 → −5 → 10, Roll auf 15 und Ausstieg 16. Bei 12 bp je Seite 1,224 Kosten und +18,776 Long bzw. −21,224 Short. [Copilot #3449](https://github.com/Achi1984/meridian/pull/3449) bei 0a92df6dbed57281b662e0fb33167552fb55fd0c. Sechs Tests bestanden. [Abgleich](agent_check.py) mit `python agent_check.py PFAD_ZU_SA03 PFAD_ZU_SA06` bestätigt beide Rollbeispiele und 150/150 VWAP-Werte auf einzeln vorgelegten Büchern. Die Copilot-Referenz sortiert nach Empfang, die Hauptprüfung nach Anfrage mit zusätzlicher Zeitkontrolle. Die Einzelbuchprüfung verifiziert keine Gleichheit bei überlappenden Anfragen.
