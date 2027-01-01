# SA21–40 · Stand 01.01.2027

[Vorabfestlegung #3451](https://github.com/Achi1984/meridian/issues/3451) um 09:07:50 UTC. [Regeln und Daten des Ausgangsvergleichs #3450](https://github.com/Achi1984/meridian/tree/1747f1f530e84a2d44db3c3ec860ff93e1344ba3/research/sa01-20). Ausschließlich Forschung. Weder iOS noch Konten, Zeitpläne oder M19.183 wurden geändert.

**Entscheidung** · RE134 bleibt erster Prüfkandidat. Der Vorsprung konzentriert sich auf wenige Kalenderabschnitte und hängt von den Kosten ab. ALGO 120 hat keine lückenlos belegte Ausführung. MT bleibt ohne verifizierte historische Nettoabrechnung. Keine Handelsfreigabe.

## RE134 · SA21–25

* SA21 hält das bisherige 5-%-Volatilitätsziel, 63 Tagesrenditen, monatliche Entscheidung, Ausführung zum folgenden Schluss und 100-%-Obergrenze fest. Zwei Zeitfenster, zwei Kostenstufen und zwei Ausführungsverzögerungen. Die acht Fälle teilen sich die Historie.
* SA22 [rekonstruiert](re21.py) beide Depots aus den täglichen TS61-Modellwerten mit eigenständiger Kostenberechnung. Endwerte, annualisierte Renditen, Rückgänge, Volatilitäten und zusätzliche Gebühren stimmen in allen 16 Einzelpfaden. Das prüft die Rechnung ab TS61. Es validiert keine Einzelfills.
* SA23 zerlegt die Differenz pro Tag symmetrisch. Der mittlere investierte Anteil multipliziert mit der Renditedifferenz ergibt den Beitrag der zugrunde liegenden Modellkurven. Die mittlere Rendite multipliziert mit dem Unterschied der Anteile ergibt den Gewichtungsbeitrag. Die zusätzlichen Kosten gehen separat ein. Die Verkettung mittelt beide Reihenfolgen. Im jüngeren Basisfall mit erster Ausführung ergeben −308,42 USD, +379,83 USD und −4,59 USD zusammen rund +66,81 USD auf 1.000 USD Startwert. Diese Komponenten sind voneinander abhängig. Kein kausaler Nachweis für besseres Timing.
* SA24 [48 Kalenderabschnitte](years.csv) werden jeweils auf 1.000 USD umbasiert. Der stärkste Abschnitt je Fall maximiert den Quotienten der Vermögensfaktoren RE134/RE81. Die vier frühen Vergleiche verlieren 2017, drei spätere 2024 und der jüngere Stressfall mit erster Ausführung Mai bis Dezember 2020. Anfangs- und Endjahre enthalten Teiljahre.
* SA25 entfernt die betreffenden Tagesrenditen aus beiden Pfaden, lässt alle übrigen Gewichte und Kosten unverändert und verkettet neu. Das ist eine Konzentrationsprüfung auf bekannter Historie. Kein tatsächlich handelbarer Ausstieg und kein unabhängiger Marktzeitraum.

| Differenz RE134 minus RE81 je 1.000 USD | Original, Verzögerung 1 / 2 | Ohne stärksten Abschnitt, 1 / 2 |
|---|---:|---:|
| Mai 2015–Dez. 2019 Basis | +131,53 / +128,21 | +10,65 / +9,97 |
| Mai 2015–Dez. 2019 Stress | +103,66 / +100,72 | −11,27 / −11,77 |
| Mai 2020–Nov. 2026 Basis | +66,81 / +67,02 | +15,98 / +11,83 |
| Mai 2020–Nov. 2026 Stress | +31,69 / +32,54 | −11,42 / −14,14 |

[Alle Ergebnisse](attribution.csv). Die letzten Daten stammen vom 30.11.2026. Ab dokumentierter Auswahl liegen hier null neue RE-Tage vor. Für die spätere Prüfung den unveränderten Stand #3450 gegen dieselbe RE81-Kontrolle ab der Auswahl führen. Entscheidungen und Fehlversuche erhalten, bei Regeländerung eine neue Serie beginnen. Kein neuer Sammler aktiviert.

## ALGO 120 · SA26–30

SA26 prüft Konto f9f7c5505166a225fcb8d92cb53efb4c77c29139 bis 08:45 UTC gegen neun Abschlüsse und 18 Handelsschritte. Modellnetto +68,42 USDT. SA27 findet 26,93 Minuten mediane Verzögerung bis zum Einstiegsprotokoll. Die tatsächliche Signalzeit bleibt unbekannt. Die letzte Protokollzeit am 30.12. um 10:56 UTC liegt vor der ersten vorliegenden QF71-Probe am 31.12. um 11:19 UTC.

SA28 liest alle 14 QF71-Archive im [Manifest #3437](https://github.com/Achi1984/meridian/blob/3fe1c6115411fe4f7d5b46128c9000a3f9d6f29d/research/qf171/manifest.json) bis 01.01. um 01:53 UTC. Je UTC-Minute zählt die erste Anfrage, bei Gleichstand die Quellenkennung. Aus 1.050 Proben bleiben 870 von 875 Minuten. Die früheren 75 Aufnahmen sind darin enthalten. SA29 prüft beide Seiten binnen 60 Sekunden, zehn ALGO je Kontrakt, auf ganze Kontrakte abgerundete 1.000 USDT am besten Ask. In 870 Minuten reicht die Tiefe auf beiden Seiten. Median der Antwortdauer 238 ms. Unterschied zwischen mengengewichtetem Kauf und Verkauf desselben Buchs 6,37 bp im Median vor Kosten. Keine Addition zur bestehenden Pauschale.

SA30 [gesonderte QF131-Abdeckung](coverage26.json) ab Mitternacht bis 08:45 UTC aus Lauf 53114901807, Artefakt 18391289340. 513 von 525 Minuten beobachtet, neun fehlen, drei explizite Lücken. Die 513 Prüfungen belegen nur die kleine technische Prüfgröße. Keine zusätzliche volle Ausführung. [Ergebnis](algo26.json) 0/9 belegte Paare, ausführbarer Gewinn unbekannt. [OKX](https://www.okx.com/historical-data) bietet historische L2-Daten an. Auch bei vorhandenen Börsenbüchern fehlen damit weiterhin die ursprünglichen Empfangszeiten des Systems und eigene Fills.

## MT · SA31–35

SA31 [Inventur](mt31.json) der drei gespeicherten Stände, 17 Kurventage, vier nachträgliche Änderungen. Kein Tag enthält alle Einzelbestätigungen. SA32 verlangt einen vollständigen Abrechnungskalender und eindeutige Laufzeiten. SA33 prüft Stückzahlen, Rollfolge, beide Preise und Gebühren. SA34 trennt Finanzierung je Intervall. Fehlende Angaben sperren die Abrechnung. SA35 stellt die Modellgewichte um 03:46 UTC gegenüber. Long 1,69 %, Short 29,27 %, netto −27,58 %. Darin ETF-Shorts 6,61 %. Ein Prozentpunkt zusätzliche jährliche Leihkosten nur darauf ergäbe rund 0,00181 USD für diesen Tag je 1.000 USD (ACT/365). Keine tatsächliche Kostenschätzung.

[Abrechnungsmodell](mt31.py) bleibt getrennt vom Betrieb. [CME](https://www.cmegroup.com/articles/faqs/access-to-cme-group-settlement-data-faq.html) dokumentiert Settlement-Daten. [IBKR](https://www.interactivebrokers.com/support/faq/content/determine-whether-there-cost-borrow-104941049) erläutert die Abhängigkeit der Leihkosten von Angebot und Nachfrage. Historische Einzelkontrakte mit damaligen Beständen, Rollabrechnungen, ETF-Leihkosten und Krypto-Funding sind in den geprüften Ständen nicht vorhanden. Keine Ersetzung durch heutige Sätze. Keine korrigierte historische Rendite.

## Risikoprüfung · SA36–38

[Isolierte Simulation](risk36.py) für Long-Positionen in ganzen Stücken. SA36 rundet das kleinere Limit aus 0,5 % Stopprisiko inklusive Stückkosten und 30 % Nominal ab. Beispiel 10.000 USD, Einstieg 100, Stop 98, Kosten 0,20 ergibt 22 Stück. SA37 sperrt neue Einstiege ab 1 % Verlust gegenüber UTC-Tagesbeginn bis Mitternacht oder ab 10 % Rückgang vom Höchststand dauerhaft innerhalb des Laufs. SA38 prüft Doppelmeldungen, vorhandene Position und fehlenden Tagesanfang. Zustand nur im Arbeitsspeicher, keine Brokeranbindung, keine Ausstiegsbeschränkung. Dies ist ein Test der früheren Screenshot-Grenzen, keine Empfehlung zur Aktivierung.

## Recherche und Gegenprüfung · SA39–40

[Alle acht Seiten nachgerechnet](post.md) · [Simulation](luck.json). Die Diskussion bei [QuantConnect](https://www.quantconnect.com/forum/discussion/4515/feature-request-variable-parameters-and-optimization-with-in-sample-versus-out-of-sample-analysis/p1) und die [Arbeit von Harvey, Liu und Zhu](https://academic.oup.com/rfs/issue/29/1) betreffen die Auswahl unter vielen Tests. Die 28,29 % des Posts gelten für unabhängige Zufallsregeln mit festem Schwellenwert. Für die überlappenden Meridian-Varianten ist keine projektweite Fehlerwahrscheinlichkeit bestimmt.

22 lokale Tests, sechs Claude-Tests und elf Copilot-Tests bestanden. [Claude #3452](https://github.com/Achi1984/meridian/issues/3452), Lauf 53117266300, Artefakt 18391679007. [Copilot #3454](https://github.com/Achi1984/meridian/pull/3454) Stand 12020e97103718cebe986d8bd3754ebe3e9be1c4. [Direkter Abgleich](compare40.py) bestätigt die beiden Binomialwahrscheinlichkeiten, beide Jahresrenditen und Sharpe-Werte sowie 468 synthetische Größenentscheidungen. Die Größenprüfung gilt für Einzelentscheidungen. Die zeitlichen Sperren wurden separat lokal getestet.

## Reproduktion

Frische Arbeitskopie mit beiden Forschungsordnern und den Git-Objekten aus ../sa01-20/sa_inputs.sh. Python 3.12, pandas und NumPy 2.3.5. Im Ordner sa21-40 mit `sh reproduce40.sh --fetch-from-clone` starten. Bei bereits bereitgestellten Eingaben im Vorgängerordner genügt `sh reproduce40.sh`. Dieser Weg wurde mit den von GitHub abgerufenen Dateien in einem separaten Verzeichnis getestet. Für die externe Gegenrechnung `python compare40.py PFAD_ZU_SA40_CLAUDE PFAD_ZU_SA36_COPILOT`.

Die [fixierten Daten](sources26.json) sind als bereinigte Auszüge enthalten. Optional erzeugt `python extract26.py` aus den Originalarchiven die beiden Auszüge neu. Die Laufnummer der 14 Archivdateien steht jeweils im Namen. Aufbewahrung der GitHub-Artefakte ist zeitlich begrenzt. Spalten in minutes26.jsonl sind UTC-Minute, Anzahl, Anfrage, Quelle, Börsenzeit, Antwort, Ask- und Bid-Stufen. Zeiten in Millisekunden.