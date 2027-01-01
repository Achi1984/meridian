# Meridian AI Scalper · Paper-Labor

Drei voneinander getrennte Konten mit je 1.000 virtuellen USDT. Das Programm hat ausschließlich lesenden Zugriff auf öffentliche Marktdaten. Es enthält keine Börsenschlüssel, keine privaten Endpunkte und keine Orderfunktion, auch keine Demo-Orders.

## Start und Reproduktion

Python 3.12. Aus dem Verzeichnis scripts/ai_scalper ausführen. Für einen Replay genügen die Standardbibliotheken. Der öffentliche Datenstrom benötigt websockets.

```sh
python -m unittest -v
python -m pip install -r requirements.txt
python runner.py /tmp/meridian-session --seconds 3600
python runner.py /tmp/meridian-replay --replay /tmp/meridian-session/ticks.jsonl
```

Der erste Parameter muss jeweils ein neuer Ordner sein. Ohne Sekundenlimit endet die Sitzung bei Abbruch oder Fehler. In einem zweiten Terminal lässt sich der Sitzungsordner lokal anzeigen.

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory /tmp/meridian-session
```

[Dashboard im lokalen Browser](http://127.0.0.1:8765/). Alternativ index.html öffnen und status.json importieren. Die Anzeige liest ausschließlich Daten. ticks.jsonl enthält die Eingaben, trades.jsonl die Abschlüsse und status.json die letzte Bewertung inklusive offener Positionen. Datensätze mit offenen Positionen bleiben am Ende offen. Abgebrochene Sitzungen nicht als abgeschlossene Handelsläufe auswerten. Kein automatischer Neustart mit frischem Kapital. Jede Sitzung beginnt separat und trainiert ein neues Modell.

## Daten und Signale

[OKX API](https://www.okx.com/docs-v5/en/), öffentliche USDT-Swaps BTC, ETH und SOL. Je UTC-Sekunde die letzten fünf Geld- und Briefstufen sowie aggregierte Taker-Käufe und -Verkäufe. Der Sammelprozess wartet 400 ms auf Nachzügler. Das Orderbuch darf bei Sekundenschluss höchstens 750 ms alt sein. Fehlende einzelne Trades sind trotz Prüfungen möglich. Kontraktgrößen am 19.12.2026 per public/instruments geprüft. BTC 0,01, ETH 0,1, SOL 1 Basiseinheit pro Kontrakt, jeweils 0,01 Kontrakte als Schritt. Vor erneutem Einsatz auf Änderungen prüfen.

Ab 301 zusammenhängenden Sekunden sind beide Richtungen verfügbar. Je Strategie maximal eine Position über alle drei Märkte. Bei gleichzeitigen Signalen gilt die feste Reihenfolge BTC, ETH, SOL.

| Bot | Regel für Long, für Short spiegelbildlich |
|---|---|
| S1 Orderflow | Fünf Sekunden Kaufüberschuss über 45 % des Volumens, drei Sekunden Orderbuchübergewicht über 30 % und Kursanstieg über 2 Basispunkte. |
| S2 Liquidity Sweep | In fünf Sekunden das Tief der vorigen 296 Sekunden um mehr als 5 Basispunkte unterschreiten, darüber zurückkehren und positiven Netto-Kaufdruck zeigen. |
| S3 Momentum | Ausbruch über das vorherige 291-Sekunden-Hoch um mehr als 3 Basispunkte bei positivem Kaufdruck und mehr als doppeltem Medianvolumen der 29 vorherigen Zehnsekundenblöcke. |

Signaltreffer zählen auch Wiederholungen und Treffer während offener Positionen. Verworfene Einstiege zählen reservierte Signale, die im nächsten Sekundenstand scheitern.

## Ausführung und Schutzregeln

- Entscheidung zum Sekundenschluss und Simulation am nächsten Sekundenstand. Gewichteter Preis aus maximal fünf Stufen. Zusätzliche Slippage 2 Basispunkte und Gebühr 5 Basispunkte je Seite als Modellannahmen. Spread und Slippage stecken im Preis. Offene Ergebnisse berücksichtigen geschätzte Ausstiegskosten, die Kostenzeilen nur ausgeführte Seiten. Kein Modell der eigenen Marktwirkung nach der Ausführung.
- Höchstens 4 Basispunkte Spread beim Einstieg. Positionsgröße auf Lots abgerundet. Risikoziel 0,25 % inklusive geschätzter Kosten, maximal einfacher Kontowert als Nominal. Stop 0,30 %, Ziel 0,60 % des Einstiegskurses. Nach spätestens 300 Sekunden Ausstieg bei intakten Daten. 30 Sekunden Pause. Ab 2 % Tagesverlust inklusive offener Bewertung erfolgt ein Ausstiegssignal und bis zum nächsten UTC-Tag kein neuer Einstieg. Lücken, Sprünge und Verzögerungen können die Verlustziele überschreiten. Intrasekundenbewegungen bleiben unsichtbar.
- Keine Einstiege ab 310 Sekunden vor Funding. Vorgezogene Termine lösen einen vorzeitigen Ausstieg oder einen Datenstopp aus. Funding bleibt für vollständig beobachtete Positionen null. Prognosen werden nie als Zahlung gebucht. Bei unklarer Abrechnung, unzureichender Ausstiegstiefe oder Datenfehlern stoppt das Programm und bewahrt die letzte gültige Bewertung.
- Die KI ist eine laufend trainierte logistische Regression je Bot. Sie schätzt bei der Eröffnung anhand von Orderbuch, Taker-Fluss und Spread die Wahrscheinlichkeit eines positiven Nettoabschlusses. Erst nach Abschluss erfolgt die Aktualisierung. Der Brier-Wert misst den mittleren quadratischen Prognosefehler gegenüber einer geglätteten historischen Trefferquote. Kleinere Werte sind besser. Die KI verändert keine Order und kein Limit.

## Auswertung

Zuerst mindestens 500 Abschlüsse je Variante und mehrere Marktphasen sammeln. Danach auf späteren, getrennten Zeiträumen mit eingefrorenen Regeln prüfen. Nettoergebnis, Kostenanteil, maximalen Drawdown und Ergebnis ohne die besten Trades vergleichen. Ein guter Brier-Wert allein sagt nichts über die Höhe der Gewinne oder Verluste aus. Es gibt keine automatische Handelsfreigabe.

## Dauerbetrieb mit service.py

Der separate Linux-Dienst speichert nach jeder vollständigen Sekunde die drei Konten, Modelle, Positionen, ausstehenden Signale und den relevanten Marktverlauf in einer SQLite-Transaktion. ticks enthält rund 24 Stunden, trades und gaps die gesamte Sitzung. Nur eine Instanz darf auf dem beschreibbaren, dauerhaften lokalen Volume arbeiten. Kein öffentliches HTTP-Verzeichnis auf diesem Volume einrichten. Für eine lokale Ansicht status.json in index.html importieren.

```sh
# Aus dem Repo-Stamm bauen
docker build -f scripts/ai_scalper/Dockerfile -t meridian-scalper .
# Genau einmal auf einem neuen Volume mit Schreibrecht für UID 10001
docker run --rm -v scalper-state:/data meridian-scalper --init
# Derselbe Datenträger bei jedem Start
docker run -d --name meridian-scalper --restart unless-stopped -v scalper-state:/data meridian-scalper
```

Der Dienst benötigt keinen Port und keine Zugangsdaten. Vor einer Bereitstellung WebSocket-Zugriff zum öffentlichen OKX-Endpunkt, dauerhafte Schreibrechte und Systemzeit prüfen. Ohne bestehende Datenbank bricht der normale Start ab. Das verhindert einen stillen Kapitalreset bei verlorenem Volume. Bei einem Fehler in der Datenbank den Dienst anhalten und die Daten vor einer Reparatur sichern.

Bei einem Netzfehler versucht der Dienst die Verbindung mit wachsendem Abstand erneut. Mit lückenlosen Ticks läuft die Berechnung unverändert weiter. Nach einer Zeitlücke werden alte Einstiege verworfen und 301 frische Sekunden gesammelt. Offene Positionen werden beim ersten vollständigen Buch nach der Lücke simuliert glattgestellt. Das Ergebnis zählt im Kontostand, wird als Datenlücke ausgewiesen und weder fürs Modell noch für die 500 verwertbaren Abschlüsse verwendet. Bei möglicher Funding-Überschneidung oder fehlender Ausstiegstiefe stoppt die Verarbeitung. Keine geschätzten Ausstiege nachtragen. Erst die fehlende Markthistorie und Abrechnung prüfen. Bei einem Neustart ohne Klärung bleibt die Funding-Sperre bestehen.

Die Startbefehle für runner.py oben betreffen einzelne, separate Messläufe. Diese werden nicht in die Dauerbilanz importiert.

## Kostenfilter im parallelen Papertest

Der Northflank-Worker vergleicht ab dem ersten übernommenen Tick je Prozess zwei neue Gruppen mit je 1.000 virtuellen USDT je Strategie. Die bisherigen drei Konten und der Status-Endpunkt bleiben getrennt. Nur bereits im Hauptjournal gespeicherte Sekunden werden verglichen. Eine dort verworfene Sekunde steht keiner Variante zur Verfügung. Bei eigener unzureichender Ausstiegstiefe überspringt die betroffene Vergleichsgruppe den Tick und übernimmt die bestehende Lückenregel. Kontroll- und Filtergruppe benutzen dieselben Kosten, Verzögerungen, Funding-Sperren und Tagesgrenzen. Kein KI-Entscheid über Einstiege.

Die Filtergruppe verlangt eine Spanne der letzten 301 Messungen von mindestens zweimal den geschätzten Kosten für Ein- und Ausstieg (zweimal Gebühr und Slippage plus aktueller relativer Spread). Orderflow und Momentum brauchen zusätzlich eine Bewegung der letzten Minute in Signalrichtung von mindestens der Hälfte dieser Kosten. Liquidity Sweep bleibt eine Umkehrstrategie. Die Spanne sagt keinen Gewinn voraus.

Der Vergleich schreibt nur die letzte Minutenübersicht in comparison-v1.json und etwa alle zehn Minuten einen aggregierten Logeintrag cost-v1. Nach einem Neustart beginnt für beide Vergleichsgruppen ein neues Fenster mit neuer Startzeit. Nur gleichzeitige, fehlerfreie Bewertungen vergleichen. Fehlende Zeiträume, abweichende Bewertungszeitpunkte, Kosten bei offenen Positionen und kleine Stichproben beachten. Kein automatischer Wechsel. Die ursprünglichen Paperkonten bleiben dauerhaft in SQLite.

Für einen wiederholbaren Vergleich innerhalb der aufbewahrten Tickdaten auf einer Kopie des Journals aus diesem Verzeichnis ausführen:

    python comparison.py /pfad/ledger.sqlite START_UNIX ENDE_UNIX

Start und Ende sind inklusive. Die beiden getrennten Teilfenster starten jeweils ohne Position, Vorlauf oder gelerntes Modell. Ihre Ergebnisse lassen sich wegen Tagesgrenzen und Pfadabhängigkeit nicht zum durchgehenden Ergebnis addieren. Die Prognose des Funding-Satzes wird nie als tatsächlich abgerechnete Zahlung behandelt.

### Sentinel und Feedqualität

Der bestehende Paper-Worker führt pro Prozess einen eigenen Sentinel-Test mit
1.000 USDT für BTC, ETH und SOL aus. Die drei bisherigen Konten bleiben
im Ledger. Sentinel und der laufende Forward-Vergleich starten beim Neustart
neu. Nach 301 vollständigen Sekunden sucht Scout alle fünf Sekunden nach
Volumenschüben mit gerichtetem Orderfluss. Ab 85 Punkten prüft Sentinel
vor einer Freigabe und am Folgetick erneut die Ausführbarkeit. Auch schwächere
Signale werden auf Risiken geprüft. Maximal eine Position. Summierte simulierte
Ergebnisse abgelehnter Signale können zeitlich überlappen und sind kein Konto.

Kurze Ausfälle verwerfen die komplette Sekunde und lassen die Verbindung
höchstens zwei Fehlersekunden bestehen. Kein Auffüllen. Eine Ausführung
benötigt ein neues Buch nach Übergabe der letzten gültigen Gruppe. Nach Lücken
beginnt der Vorlauf neu. Die Statistik zählt bis zur letzten verarbeiteten
Sekunde einschließlich Neustartlücken. Eine laufende Unterbrechung wird erst
bei Wiederaufnahme messbar. /status.json bleibt intern.

### Originaltrades und Kandidat risk-confirm-v2

Im Worker liest `python -B attribution.py /data/scalper-v1/ledger.sqlite`
die gebuchten Abschlüsse bis zum festgehaltenen Ledger-Zeitpunkt ohne lange Lesesperre. Die Einzelzeilen
enthalten Zeit, Bot, Richtung, Kosten, erstes Veto und zusätzlich die
Scout-Bestätigung zum ursprünglichen Signal. Nach Ablauf des 24h-Buchfensters
bleiben die betreffenden Ergebnisse unbekannt. Das ist eine Filteranalyse,
keine Simulation eines Sentinel-Gesamtkontos. Vollständige Berichte nur
privat auf dem Volume ablegen, nie in Git oder öffentlichen Logs.

Der prospektive Test in comparison-v1.json führt drei weitere isolierte
Konten im Feld candidate. Zweifache Risikoprüfung bei Signal und Ausführung.
S1 und S3 benötigen zusätzlich eine 60s-Bewegung mindestens in Höhe der
geschätzten Hin- und Rückkosten sowie eine gleichgerichtete 10s-Bewegung.
S2 bleibt eine Umkehrstrategie. Die ursprüngliche Symbolpriorität bleibt
erhalten. Kein Nachrücken bei einem Veto. gateBlocks zählt nur zusätzliche
Sperren, rejected enthält auch verworfene Ausführungen. bookedCosts erfasst
gebuchte Fills. Equity bewertet inklusive geschätzter Schließungskosten.
Ein Vergleich ist nur bei gleichem asof und ohne Auswertungsfehler zulässig.
Der Test startet wie die beiden Kontrollen bei jedem Worker-Neustart neu.

### Privater Lesecheck für Meridian 11

In der autorisierten Northflank-Sitzung des Gateway-Dienstes achi-meridian
im App-Verzeichnis ausführen. Die Anmeldung bleibt im Gateway-Prozess.
Es werden weder Passwort noch Portfolio-Inhalte ausgegeben. Kein neuer
Endpunkt und kein Ersatz für die visuelle Browserprüfung.

```sh
node --input-type=module -e '
import {scalperSnapshot} from "./v11/scalper-cards.js";
const base="http://127.0.0.1:"+Number(process.env.PORT||10000)+"/api/private/";
const get=(path,auth)=>fetch(base+path,{redirect:"error",signal:AbortSignal.timeout(8000),
 headers:auth?{authorization:"Bearer "+process.env.MERIDIAN_READ_TOKEN.trim()}:{}});
const lock=await get("scalpers",false);
await lock.body?.cancel();
if(lock.status!==401||!process.env.MERIDIAN_READ_TOKEN?.trim())throw Error("Read check unavailable");
const login=await get("portfolio-history?range=1w",true);
await login.body?.cancel();
if(!login.ok)throw Error("Login failed");
const r=await get("scalpers",true);
if(!r.ok)throw Error("Scalpers unavailable");
const v=scalperSnapshot(await r.json());
if(!v.sentinel||!v.gapStats||v.halted||v.sentinel.state==="Datenstopp"||
 Math.abs(Date.now()/1000-v.asof)>30)throw Error("Incomplete or stale");
console.log(v.asof,v.bots.map(b=>[b.id,b.state,b.trades]),v.open,v.net,v.sentinel.state,v.gapStats.events24h)'
```

### Maker Scalper / Taker-Kontrolle

Jede Worker-Sitzung beginnt mit zwei separaten Paperkonten von je 1.000 USDT.
Sie haben keine Auswirkungen auf Ledger-Konten, Forward oder Sentinel.
BTC, ETH und SOL werden nach 301 lückenlosen Sekunden auf die vorhandenen
S1/S2/S3-Signale geprüft. Jeweils erstes passendes Signal in Symbol- und
Strategiereihenfolge, Sentinel-Risikoprüfung für beide Konten am Signal und
am nächsten Buch. Beide Seiten starten mit der kleineren zulässigen Menge.
Nächster Versuch erst, wenn beide Konten frei und aus der Handelspause sind.

Das Limit ist der eigene beste Geld-/Briefkurs zum Signalzeitpunkt.
Modellierte Platzierung am nächsten Buch, dann zehn volle Sekunden Laufzeit.
Ein sofort marktgängiges Limit wird storniert. Die Kontrolle kauft bzw.
verkauft sofort am Platzierungsbuch. Für den passiven Einstieg muss ein
entgegengesetzter Trade strikt über die Grenze hinaus gehandelt haben.
Nur die Menge am extremsten Preis der Sekunde zählt, gerundet auf volle
Lots, höchstens bis zur Ordermenge. Nach Teilfüllung verfällt der Rest.
Die exakte Warteschlange ist unbekannt. Das ist eine Ausführungsannahme.
Ohne neu aufgezeichnete Tradepreise keine rückwirkend angenommenen Fills.
Markierung und Stopprüfung erst mit einem Buch nach der Ausführung.
Der Vergleich nach zehn Sekunden verwendet den Mittelkurs relativ zum
Einstieg und lässt unterbrochene Beobachtungen aus.

Gebührenannahmen: 2 Basispunkte Maker, 5 Basispunkte Taker. Taker-Einstieg
und beide Ausstiege verbrauchen Buchvolumen inklusive Spread und modellierter
Slippage. Bestehende Stop-/Zielregeln und UTC-Tageslimit. Keine Eröffnung
über Funding hinweg. Bei unsicherem Funding keine erfundene Abrechnung.
Bei Datenlücken Limit stornieren und offene Positionen am nächsten
ausführbaren Buch schließen. Die Differenz der Konten umfasst auch nicht
erhaltene Fills und Teilmengen und ist keine reine Gebührenersparnis.

### Beobachtung und Ausführung

Ein echtes Buch der richtigen Sekunde bis 750 ms Alter darf für den
Vorlauf zählen. Liegt sein Zeitstempel vor oder auf der vorherigen
Übergabe, gilt executionReady=false. Keine Einstiege, Limitfüllungen
oder Exitbuchungen auf diesem Buch. Ein geplanter Ausstieg bleibt bis
zum nächsten ausführbaren Buch erhalten. Es gibt keine synthetischen
Bücher. Ältere Aufzeichnungen ohne Flag waren bereits streng gefiltert.

Fehlt ein Markt tatsächlich, bleibt die vollständige Ledger-Sekunde
aus. Der Maker kann für die anderen Märkte bis zu zwei echte Beobachtungen
aus derselben Verbindung übernehmen, ausschließlich als Historie.
Bei Lücken bleiben die bisherigen Regeln für aktive Orders und Positionen
in Kraft. Pro Markt sind 301 zusammenhängende Sekunden erforderlich.
Der Vorlauf im Dashboard zeigt das längste Fenster. Bereit bedeutet,
dass mindestens ein Markt genügend Historie hat. Im Minutenbericht zeigen
makerWindows, observationOnly und makerChecks den Fortschritt je Markt,
die Zahl der reinen Beobachtungen und die Gründe für abgewiesene Signale.

### Paralleler Maker-Tiefentest

PairedMaker führt den vorhandenen Maker unverändert weiter. Seine tatsächlich
platzierten Limits liefern V2 Preis, Zeit und Obergrenze. Beide Konten starten pro
Prozess mit 1.000 USDT. V2 kann bei Restposition, Handelspause, Tageslimit oder
unvollständiger Tiefe verzichten. V2 nimmt höchstens die V1-Füllung, ihre eigene
Ordergröße und damit höchstens die belegte Menge. Keine zweite Order am Markt.

Vorab gewählte Modellwerte: V2 riskiert rechnerisch höchstens 0,25 % inklusive
Kostenpuffer und begrenzt die Menge zusätzlich auf 20 % des Minimums der letzten
fünf ausführbaren Sekundenbücher auf der Ausstiegsseite (jeweils fünf Stufen).
Unter dem Doppelten der Restmenge wird eine Reduktion für das nächste
ausführbare Buch vorgemerkt. Sie umfasst bis zur halben Position, begrenzt
auf ein Viertel der sichtbaren Tiefe, auf Lots gerundet (mindestens ein
verfügbares Lot). Bei Stop, Ziel, Zeitlimit, Tageslimit oder Datenlücke wird
die ganze Restposition zur Schließung vorgemerkt und gegebenenfalls über
mehrere Bücher abgewickelt. Keine doppelte Volumennutzung je Exit-Tick.

Die Kontoanzeige bewertet zum simulierten Ausstieg inklusive Gebühren.
Reicht die Tiefe dafür nicht, bleibt der Vergleich bis zur nächsten
belastbaren Bewertung offen. Spread und Slippage sind in den Ausführungspreisen
enthalten. Gebuchte Gebühren enthalten auch offene Positionen. Vollständig
geschlossene Trades werden erst mit dem letzten Lot realisiert. Ungeklärtes
Funding stoppt die Variante. Ausführungen sind simuliert, die genaue
Warteschlangenposition und Marktreaktion sind nicht beobachtbar.

Read-only Replay im Worker mit zwei inklusiven Unix-Sekunden desselben Laufs:
python -B replay_depth.py /data/scalper-v1/ledger.sqlite START ENDE
Nur für die aktuelle Feedversion mit executionReady und Tradepreisen.
