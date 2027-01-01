# QT41–60 · Einzelpositionen, Handelbarkeit und Kelly-Sizing

01.01.2027 · [Vorabregeln #3481](https://github.com/Achi1984/meridian/issues/3481) auf [#3480](https://github.com/Achi1984/meridian/pull/3480). Offline-Auswertung, keine Änderung an laufenden Konten. Frühere Daten dienen der Diagnose. Ein unabhängiger Nachweis für künftige Gewinne steht aus.

## QT41–45 · Was steckt in RE134?

[143 Monatsziele](allocation.csv) aus [Originalstand #2898](https://github.com/Achi1984/meridian/tree/c28b9ca54ccaf4058395e75e0ddfefefc7154d4d/research/re131140). Die Originalregel zieht 25 Prozentpunkte vom Risikoanteil ab, mindestens bleiben 25 %. Der ETF-Teil verteilt sich gleichmäßig auf SPY, QQQ und GLD.

| ETF-Ziel | Je Wertpapier im ETF-Teil | Monate 2015–2019 | Monate 2020–Nov. 2026 |
|---|---:|---:|---:|
| 25 % | 8,33 % | 18 | 26 |
| 50 % | 16,67 % | 12 | 13 |
| 75 % | 25,00 % | 30 | 44 |

86 Monatsziele sehen 50 USD in BTC vor, 57 sehen null vor. Diese USD-Ziele werden getrennt aus dem Reservekonto bedient. Sie sind keine weiteren Prozentpunkte im ETF-Teil. Zwischen Umschichtungen driften die tatsächlichen Gewichte. Die vorliegenden Ziele und Gesamtvermögen erlauben keine verlässliche Aufteilung des Gewinns nach Einzelwert. Dafür fehlen die abgestimmten Stückzahlen und Kurse pro Sitzung.

## QT46–50 · Internationale Abdeckung

[Instrumentenvergleich](overlap.csv). RE134 und MT teilen SPY, QQQ und BTC. MT hält in der Momentaufnahme in diesen drei Märkten negative Gewichte. GLD und XAU hängen beide von Gold ab und haben unterschiedliche Ausführungsbedingungen. Über EWY besteht bereits ein Bezug zu Südkorea mit −1,18 % im MT-Modell. Der Vergleich erfasst direkte Instrumente. Eine vollständige Länderaufteilung der Fonds und eine Korrelation der Nettoerträge fehlen. Die historischen Ziele enden vor Beginn der MT-Reihe. Es wäre unzulässig, diese Positionen im Nachhinein gegeneinander aufzurechnen.

## QT51–55 · ALGO 120

[Alle neun Abschlüsse](proxies.csv) und [aktueller Prüfstand](joint.json). Gegenrechnung mit dem ersten Open einer vollen Minute nach Beobachtung für beide Seiten. Pro Einstieg werden 1.000 USDT durch den jeweiligen Einstiegspreis geteilt. Die verbliebene Finanzierung wird als gebuchter Betrag übernommen. Der Gebührenbetrag hängt von der jeweiligen Ein- und Ausstiegssumme ab. Alle ursprünglichen Modellwerte werden einzeln reproduziert.

| Variante | Summe USDT |
|---|---:|
| Verbuchtes Paperergebnis | +68,42 |
| Minutenpreise bei 7 Basispunkten je Seite | +88,29 |
| Minutenpreise bei 14 Basispunkten je Seite | +75,62 |
| Letzte Zeile ohne die drei größten Gewinne | −4,97 |

Die späte Beobachtung wirkte in dieser kleinen Stichprobe teils günstig. Stoppreihenfolge, Spreads und Teilausführungen lassen sich aus diesen Minutenpreisen nicht rekonstruieren. Keine bestätigte Handelsrendite. Die separate TS81-Probe 53125787495 ohne Signal ergab 3,38 Basispunkte für einen sofortigen Hin- und Rückhandel vor Gebühren. Das Konto 53127092225 bis 10:30 UTC hat neun Abschlüsse. Die ZIP-Prüfsummen stehen in [latest.json](latest.json).

## QT56–59 · MT und gemeinsames Risiko

Der MT-Stand um 03:46 UTC enthält 30,96 % Brutto- und −27,58 % Nettogewicht. Es gibt keine bestätigten Finanzierungszahlungen für die 135 erwarteten Marktintervalle. Die Spalte daily_short_cost_per_extra_1pp_on_1000 in joint.json rechnet die absoluten Short-Gewichte bei unveränderter Position auf einen zusätzlichen Prozentpunkt pro Jahr und 365 Tage um. Diese einheitliche Sensitivität ist keine Annahme über reale Kredit- oder Funding-Sätze. Weder eine Nettorendite des Verbunds noch ein gemeinsamer Kelly-Anteil kann daraus abgeleitet werden.

## QT60 · Kelly für das gesamte Inventar

[Abdeckung je Strategie-ID](kelly.csv) und [Schätzungen vor dem jeweiligen Einstieg](walk.csv). Das eingefrorene Inventar vom 30.12.2026 enthält 316 Zeilen und 314 unterschiedliche IDs. Vergleiche, Forschung und geschützte Einträge sind enthalten. Die Zahl der IDs beschreibt nicht die Zahl laufender Bots. Zwei mehrfach erfasste IDs werden bei übereinstimmenden Inventarwerten je einmal berücksichtigt.

Die Rechnung maximiert die Summe von log(1 + f × r) für f zwischen null und eins. r ist der gebuchte Nettogewinn geteilt durch 1.000 Referenzeinheiten. Damit misst f die Skalierung eines modellierten Tradeergebnisses. Es ist weder ein Prozentsatz des Depotwerts, der am Stop riskiert werden soll, noch eine direkte Ordergröße. Unterschiedliche Ausgangsvolumina und die bereits in den Ergebnissen enthaltene Positionssteuerung begrenzen die Vergleichbarkeit.

Die Spalten full und quarter zeigen rückblickende Modellwerte. Bei rein negativen Erwartungen ist die Lösung null. Der obere Rand eins kann bei wenigen Gewinnen schnell erreicht werden. Kein Wert ist freigegeben. Die Viertelung und die Untergrenze von 30 vorherigen Abschlüssen sind vorab gewählte Untersuchungsannahmen. Sie garantieren keine statistische Sicherheit.

Für jeden Einstieg zählen ausschließlich früher abgeschlossene Trades derselben ID. Gleichzeitige und offene Abschlüsse bleiben außen vor. TS61 nutzt den späteren Zeitpunkt von Ausstieg und protokolliertem Empfang. Für BTC-Regime- und Hybrid-Trades wird eine Stunde zum Exit-Bar-Zeitstempel addiert, für XRP vorsorglich vier Stunden. Das Verfahren prüft die verfügbaren Zeitstempel, keine unabhängig bestätigte Ankunft aller Informationen. Referenz ist ein konstanter Faktor 0,25 auf denselben Trades. Der Vergleich ist linear ohne Zinseszins, erneute Mindestgrößenprüfung oder gemeinsames Marginmodell.

### Ergebnisse zur Positionsgröße

| Kontostatus im Inventar | Anzahl |
|---|---:|
| Mindestens 30 Abschlüsse | 8 |
| Kürzere geprüfte Serie | 77 |
| Kein Abschluss | 23 |
| Datenqualität offen | 47 |
| Kontoeinträge gesamt | 155 |

Für alle 85 als verwertbar geführten Konten mit Abschlüssen sind 1.262 Einzelereignisse abgestimmt. Unter den übrigen 159 Nicht-Kontoeinträgen sind auch Vergleichsvarianten ohne Einzeljournal. Es werden keine Summen über Konten gebildet.

Die acht ausreichend langen Serien ergeben 306 zeitlich zulässige Skalierungsvergleiche. Sieben schneiden mit Viertel-Kelly besser ab als mit konstanter Viertelgröße. Sechs bleiben negativ, zwei bei null. Bei Breadth/noUsdPegsAndBreadth steigt der Verlust von 4,12 auf 8,58 USDT. Sieben der acht Serien gehören zur selben Runner-Familie. Maker108 liefert nur zwei Vergleiche nach der Aufwärmphase. Das ist kein Beleg für einen verallgemeinerbaren Vorteil. Für ALGO 120 liegen neun und für ALGO 240 acht Abschlüsse vor. Beide bleiben ohne vorwärts berechnete Größe.

[Portfolio-Vergleiche](comparison.csv) aus [Lauf 53128114257](https://github.com/Achi1984/meridian/actions/runs/53128114257) enthalten 58 zusätzliche Abschlüsse aus vier separaten Varianten. Die Gegenrechnungen bestätigen alle 85 historischen Kelly-Werte, 306 zeitlich getrennte Größen und 18 Preisproben.

### Herkunft der Kontodaten

- SA41 fixiert variants.csv, inventory.csv und exits.csv. Aus TS51 und TS61 stammen ALGO 120/240 und WLD. Die Zuordnung läuft über Strategie und Ausstiegszeit. Innerhalb derselben Kerze geschlossene Positionen dürfen erst nach dem protokollierten Empfang in eine Schätzung eingehen.
- [runner.csv](runner.csv) enthält nur Strategie, Einstieg, Ende und Nettoergebnis. Auszüge aus paper-dashboard-data für Top100, BTC, XRP und Whale sowie aus v12-maker-data, v12-data, v12-volume176 und mr-paper-mr10. Die Zeitgrenze je ID stammt aus variants.csv. Für jeden benutzten Auszug werden Anzahl, Nettosumme und Rest nach Abzug der bis zu drei größten positiven Ergebnisse gegen das Inventar geprüft. Keine Wallet-Adressen. Die Summenprüfung allein beweist weder einen authentischen Zeitstempel noch echte Ausführung.
- [v12.csv](v12.csv) enthält 97 Abschlüsse aus 15 Datenzweigen gemäß refs.txt im Inventar. [Claude-Lauf 53127918596](https://github.com/Achi1984/meridian/actions/runs/53127918596) las die Exit-Ereignisse und für Maker die Positionszeit. Die Vergleichskonten sind separat.
- Die Schätzung setzt konsistente Nettoergebnisse voraus. Bei fehlenden Kosten oder ungeklärter Datenqualität bleibt sie gesperrt. Externe oder nach dem Inventarstichtag hinzugekommene Bots sind durch diesen Bestand nicht automatisch abgedeckt.

### Nachrechnen

In research/qt41-60 im vollständigen Klon mit historischen Objekten, Python 3.11+, pandas und NumPy. Der erste Befehl erzeugt ausschließlich lokale Kopien und Auswertungen.

```sh
sh run.sh --from-clone
export PYTHONPATH=../sa01-20:../sa21-40:../sa41-60:../qt21-40
python overlap.py
# Spätere Wiederholung mit denselben Daten
sh run.sh
```

Der optionale Vergleich verwendet Claudes [Kelly-Referenz](https://github.com/Achi1984/meridian/actions/runs/53127256694) aus auftrag.patch, Artefakt 18395683881, ZIP-Prüfsumme 5961800b8bca0cf3bcd4e66de06f39109afcbfa2f2f0b57a10b6a8cce6459276, und [Copilot #3484](https://github.com/Achi1984/meridian/pull/3484) auf 333c02dea9ba78f79d90924981c3f36b3a136c1c. Artefakte können ablaufen.

```sh
PYTHONPATH=../qt60-claude:../qt60-copilot:$PYTHONPATH python references.py
```

Für zusätzliche, vorher abgestimmte Papierjournale gibt es [shadow.py](shadow.py). CSV-Felder sind strategy_id, entry, exit, net, unit, reference, trade_id. Zeiten in UTC-Millisekunden, exit ist der Zeitpunkt der bekannten Abrechnung. Pro Strategie eine Währung, je Zeile Referenz 1000 und eindeutige Trade-ID. Nur vollständige Nettoergebnisse verwenden. Fehlende Trades kann dieses allgemeine Lesewerkzeug ohne externen Kontrollbestand nicht erkennen. Es schreibt ausschließlich auf die Standardausgabe.

```sh
python shadow.py trades.csv
```
