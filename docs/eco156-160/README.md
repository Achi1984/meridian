# Meridian · ECO156–160 · 28.12.2026

**Keine Freigabe.** Alle Dezemberdaten dienen der Betriebsprüfung bereits bestehender Buchungen. Kein historischer Strategietest, keine Auswahl von Parametern, keine Aktivierung und keine Änderung am Betrieb. Stichtag für Entwicklung bleibt der 30.11.2026.

## ECO156 · ALGO 240

Die unabhängige Modellrechnung verwendet die vollständigen 15-Minuten-Kerzen vom Einstieg 10:15 bis zur Ausstiegskerze 14:15 Wien. Von 0,10435 auf 0,10325 ergeben sich −10,54145 USDT brutto. Mit 7 Basispunkten je Seite und ohne Fundingtermin im Haltefenster ergibt sich −11,93407 USDT netto und kumuliert +34,27221 USDT. Die nächste Fundingzeit leitet sich aus der beobachteten Achtstundenfolge ab. Die Prüfung verwendet keine Kontoabrechnung einer Börse.

Der letzte offene Zustand in raw160/prior.json wurde um 14:27:37 Wien in GitHub-Job 161760216665 ausgegeben. Ein Ausstieg zum historischen Kerzenbeginn ist daher keine zeitgerechte Reaktion dieses Prozesses. Die ersten beiden verkaufsseitigen Umsätze nach 4,827 Sekunden summieren sich auf 62 Kontrakte zum Modellkurs. Die Modellgröße beträgt 958,31 Kontrakte. Weder verfügbare Tiefe noch tatsächliche Ausführbarkeit sind damit belegt. exitcheck.py prüft ausschließlich die Modellrechnung. report.py prüft den separaten Journalbeleg.

- https://www.okx.com/api/v5/market/history-candles?instId=ALGO-USDT-SWAP&bar=15m&after=1798464600000&limit=17
- https://www.okx.com/api/v5/public/funding-rate-history?instId=ALGO-USDT-SWAP&limit=5&after=1798464600000
- https://www.okx.com/api/v5/market/history-trades?instId=ALGO-USDT-SWAP&type=2&after=1798463711000&limit=100

**Gebucht und abgeglichen.** [Journalcommit](https://github.com/Achi1984/meridian/commit/0898537453e30ed486289003ae16b9454e1fc433), events/52306741219-1.json und state.json in raw160/delta.json und latest.json. Fünf Abschlüsse mit +34,27 USDT, keine offene ALGO-240-Position. Job 161766911842 protokolliert den Stand um 14:39:20,880 Wien, 24 Minuten und 20,88 Sekunden nach dem Modellzeitpunkt. Dies ist der Abstand zur Logausgabe, keine Messung der Orderlatenz. Der erste beobachtete verkaufsseitige Umsatz danach war nur ein Kontrakt zu 0,10370. Kein Nachweis einer vollständigen Füllung. Bereits vorhandene alternative Berechnungen im Ereignis wurden nicht ausgewertet.

- https://www.okx.com/api/v5/market/history-trades?instId=ALGO-USDT-SWAP&type=2&after=1798465171880&limit=100

## ECO157 · Gemeinsame Belastung

Die historische Rekonstruktion nutzt den unveränderten Stand ECO155, um die Spitze mit der unabhängigen Rohdatenprüfung zu vergleichen. 21 V12-Konten, 75 Abschlüsse, −630,16 USDT. Die unten behandelte Aktualisierung der Momentaufnahme ist getrennt. Am 23.12. um 00:30 waren 23 Modellpositionen mit 22.777,43 USDT Einstiegsnominal offen. Davon entfallen 14.000 USDT auf Volumen oberhalb der jeweils größten Buchung je Coin und Einstiegszeit. Das ist ein Maß für Mehrfachbelegung. Unterschiedliche Ausstiege verändern das Risiko. Kein geschätzter Einsparungsbetrag.

Die zweite Sicht raw160/accounts umfasst 21 V12-Konten und vier MR-Konten. Hinzu kommt die WLD-Basis aus paper-dashboard-data/wld-breakout-forward.json. Die Quellen haben verschiedene Zeitstände, siehe result160.json. Die Auszüge stammen von den gleichnamigen Branches aus state.json. MR ist auf die für die Prüfung benötigten Felder beschränkt. Keine Addition mit Cubrik. Für V2–V5 und weitere externe Bots liegen keine entsprechend abgestimmten aktuellen Exporte vor.

Separater Cubrik-Demostand mit 9 offenen Positionen. Bilanz und offenes Ergebnis stimmen im Auszug überein. Unter angenommener USDC/USDT-Parität entfallen 52,10 % des Einstiegsnominals auf XRP. Acht Positionen ohne hinterlegten Plattform-Stopp. Aus dem Feld lässt sich keine Aussage über andere Ausstiegslogik ableiten. Keine Änderungen.

Nach Abgleich des zusätzlichen Abschlusses ergeben die 21 V12-Konten 76 Abschlüsse mit −642,09 USDT. Das ist keine Portfoliorendite. Im getrennten Auszug über 26 Konten sind 3.100 USDT Long- und 500 USDT Short-Einstiegsnominal offen. Davon 3.000 USDT ALGO auf drei Konten. Ein gleichzeitiger Rückgang um 5 % entspricht −130 USDT, eine ungünstige Bewegung jeder Position um 5 % entspricht −180 USDT. Keine Verrechnung als gesicherter Hedge.

## ECO158 · Mehrfachsignale

| Vergleich bei 75 abgeschlossenen Buchungen | Unterschiedliche Gruppen | Gruppen mit Wiederholung | Buchungen in diesen Gruppen |
|---|---:|---:|---:|
| Coin und Einstieg | 37 | 12 | 50 |
| Zusätzlich Ausstiegszeit und beide Preise | 58 | 9 | 26 |
| Zusätzlich Einstiegsnominal und Netto auf acht Nachkommastellen | 60 | 9 | 24 |

Beispielsweise bilden ALGO 480 und die beiden 5.000er Portfoliomodelle drei jeweils dreifach vorliegende Abschlüsse ab. Die Gruppen sind keine Schätzung der statistisch unabhängigen Stichprobengröße. Die Beträge wurden nicht aus dem Journal entfernt.

## ECO159 · Stress und Sperre

Ungehebelte lineare Preisänderung auf Nominalwerte, vor Zusatzkosten und möglichen Liquidationen. Kein beobachteter Drawdown.

| Gemeinsamer Rückgang | Historische V12-Spitze, USDT |
|---|---:|
| 1 % | −227,77 |
| 5 % | −1.138,87 |
| 10 % | −2.277,74 |
| 20 % | −4.555,49 |

Die synthetischen Budgettests verwenden drei Positionen zu 1.000, 200 Tagesbudget und 1 Gebühr je Seite. Nach gebuchten 10 % und 20 % Verlusten bleiben neue Reservierungen auch nach einem Neustart blockiert. Vor Buchung eines offenen Verlustes bleibt im alten Modell eine Lücke. Die neue Vorprüfung rekonstruiert den Zustand in einer Wegwerfkopie aus einem per Prüfsumme gebundenen Archiv. Sie belastet das Budget zusätzlich mit dem offenen Verlust oberhalb der bestehenden Verlustreserve. Positive offene Ergebnisse erhöhen das Budget nicht. Fehlende, alte oder zeitlich unzulässige Kurse blockieren. Alle Testwerte sind künstlich. Keine neue produktive Grenze.

Die Prüfung autorisiert keine Order. Quelle und Aktualität des Archivpins, Echtheit der Kurse, Gleichzeitigkeit von Prüfung und Reservierung und unabhängige Wiederherstellung sind außerhalb des isolierten Tests offen.

## ECO160 · Jahresentscheidung

M19.183 bleibt am Commit 76be224287752ed6dc916646055039dbab9f281a gebunden. 50 Quellprüfsummen und Sperrdatei geprüft. Keine Ausführung der Strategie. Der Nachweis betrifft die lokale Kopie. Berechtigungen entfernter Systeme wurden nicht geändert oder zertifiziert.

| Entscheidung bis 31.12.2026, 18 Uhr Wien | Status |
|---|---|
| Daten und Code | Sperrprüfung bestanden. Vollständige Quellenabnahme, getrennte Verwahrung und Wiederanlauf offen |
| Statistischer Nachweis | Versuchszahl und Mindestdauer im eingefrorenen Plan unbestimmt |
| Unabhängigkeit | Separate Codex-Rechnung für Rohjournale und ALGO-Modell. Externe Abnahmen durch Claude und Copilot offen |
| Jahreswechsel | Sperre beibehalten. Keine Erfassung, Zwischenrenditen, Parameterwahl oder rückwirkende Freigabe |
| Technische Termine | 02.01., 15.02. und 16.06. ausschließlich als mögliche Technikprüfungen mit synthetischen Daten. Keine Termine aktiviert |

Keine Kapitalfreigabe. Vorrang haben ein unabhängiger Nachweis der Ausführungszeit und die Absicherung des Archivs gegen Rücksetzen. Die gesperrte Beobachtung wird nicht automatisch gestartet.

## Reproduktion aus dem privaten Paket

Python 3.11+ mit Zeitzonendaten. Aus dem Stammverzeichnis ausführen. GitHub enthält die Methode ohne Rohdaten.

    sha256sum --quiet -c SHA256SUMS
    python -B end140/test140.py
    python -B end145/test145.py
    python -B end150/stress.py
    python -B end155/test155.py
    python -B end160/test160.py
    (cd raw105/freeze-183 && python -B -m unittest -q test_freeze)
    python -B raw105/freeze-183/verify.py raw105/src
    python -B end160/year.py | cmp - year160.json
    python -B end160/independent160.py | cmp - verify160/result.json
    python -B end160/exitcheck.py | cmp - verify160/exit.json
    python -B end160/booked.py | cmp - verify160/booked.json
    python -B end160/tape.py | cmp - tape160.json
    python -B end160/demo.py | cmp - demo160.json
    python -B end160/report.py | cmp - result160.json
