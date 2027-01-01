# QT421–440 · Wie teuer ist ein verpasster Einstieg?

#3632 auf #3630, mit dem gemeinsamen Rechenkern aus #3636. Historischer OKX-Vergleich für Dezember 2026. Nur Forschung. Keine Änderung von Konten, Signalen oder Ausführungen.

## Ergebnis bei aktivem Verkauf bzw. Rückkauf

USDT je Serie, keine Wiederanlage. Gleiche geplante Trades pro Zeile. Nominal pro Einstieg 1.000 bei ALGO und 100 bei WLD.

| Serie | simuliert gefüllt | Taker | Maker | verpasste Gewinne | vermiedene Verluste | Maker bei doppelten Kosten |
|---|---:|---:|---:|---:|---:|---:|
| ALGO 120 |8/9|88,29|72,04|22,46|0|64,79|
| ALGO 240 |7/8|5,28|48,43|0|37,79|42,09|
| WLD |12/22|−6,55|1,30|12,78|18,76|−0,52|

Die ausgelassenen Einstiege betreffen unterschiedliche Termine. Bei sieben der acht gemeinsamen Signale unterscheiden sich die Referenzminuten. Daher lässt sich der Unterschied nicht allein der Haltedauer zuschreiben. Die acht Starttermine von ALGO 240 kommen alle auch bei ALGO 120 vor. Keine Addition oder Wertung als unabhängige Bestätigung. Bei ALGO 240 erklären 37,79 von 43,15 Vorteil nur diesen einen Ausfall. Insgesamt spart der reine Gebührentausch bei den ausgeführten Einstiegen 4,00 / 3,50 / 1,32. WLD ohne besten Maker-Trade ergibt −5,43. Deshalb keine Umstellung.

## Prüfplan und Grenzen

- QT421–425 laden TS61, trennen die drei Serien, paaren die Handelsseiten, gleichen TS51-Funding ab und verwerfen die offene Position. 39 abgeschlossene Beobachtungen. Die erste volle Minute nach Beobachtung bzw. Log zählt. Ein Logzeitpunkt belegt keine tatsächliche Signalverfügbarkeit.
- QT426–430 nutzen den Minuten-Open als aktive Referenz. Passiv 2 Basispunkte Abstand, nach außen auf 0,00001 ALGO oder 0,0001 WLD gerundet. Nur striktes Durchhandeln innerhalb dieser Minute zählt. Sonst verfällt die Order ohne Nachkauf. Aktiver Ausstieg zum Open der ersten vollen Minute nach protokolliertem Ausstieg. Keine Neuberechnung der ursprünglichen Stops.
- QT431–435 berechnen linearen Gewinn, Kosten beider Seiten, verpasste Gewinner und vermiedene Verluste sowie den Preiseffekt. In summary.csv gilt Taker − missed + avoided = matched. same_fee verwendet den Limitpreis mit aktiven Kosten. maker zieht die günstigeren Einstiegskosten ab. Annahmen je Seite in bp inklusive modellierter Reibung aktiv 7 ALGO bzw. 13 WLD, passiv 2. Funding bleibt als signierter TS51-Betrag konstant, auch bei geänderter Zeit. Keine garantierten Fills, kein Orderbuch, keine Latenz, Warteschlange oder Teilfüllung modelliert.
- QT436–440 verdoppeln Kosten, entfernen den besten Gewinn als Diagnose, prüfen den WLD-Empfangszeitpunkt, vergleichen identische Termine und prüfen die Stichprobengröße für Kelly. Jede Serie bleibt unter 30 Ausführungen. Keine Kelly-Freigabe. ledger.csv enthält die Einzelwerte.

WLD hat 22 ergänzend abgerufene OKX-Minuten in receipt.json. Bei einem späten Einstieg fallen Ein- und Ausstieg auf denselben Zeitpunkt (excluded.csv). Dessen −7,92 Maker-Ergebnis im ursprünglichen Lauf erklärt den scheinbaren Sprung auf +8,25 beim späteren Einstieg. Auf den gemeinsamen 21 Terminen (common.csv) sinkt Maker von +9,23 auf +8,25 bei einem Anstieg von 11 auf 15 Ausführungen. Taker steigt von +1,54 auf +5,02. Der Ausstiegszeitpunkt bleibt gleich.

## Reproduktion ab Branchwurzel

Vollständige Git-Historie, tar, Python 3.11+ und pandas. Nur für den optionalen erneuten Abruf mit python receipt440.py werden curl und Internet benötigt. Das Skript meldet Änderungen am vorhandenen Datenstand.

```sh
git fetch origin pull/3636/head
tmp=$(mktemp -d)
git archive c5c6fc7a2e29375523291c164f0503be8bce42cb research/btc151-160 | tar -x -C "$tmp"
cp -R research/qt421-440 "$tmp/research/"
d="$tmp/research/qt41-60"
mkdir -p "$d"
git show 4dd2d4d6ff9054db0f3be5935761d485cd869bf5:research/ts51/data/exits.csv > "$d/exits.csv"
git show ebcc356fabcc8023e0045d1e49bb78a7d7af654f:research/ts61/legs.csv > "$d/legs.csv"
git show ebcc356fabcc8023e0045d1e49bb78a7d7af654f:research/ts61/candles.json > "$tmp/research/qt421-440/candles.json"
cd "$tmp/research/qt421-440"
python replay440.py
python -m unittest
```

Unabhängige Vergleichsrechnungen mit Claude (#3633, Actions 53180770330, net_ref.py) und Copilot (#3635, passive_ref.py) stimmten überein. Mit beiden Dateien im Python-Pfad prüfen über `python -c 'from replay440 import run; from net_ref import net; from passive_ref import passive; run(net,passive)'`. Das prüft die Rechenregeln, keine Ausführbarkeit am Markt.
