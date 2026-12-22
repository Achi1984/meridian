# Meridian V12 | Strategielabor

Dieses Verzeichnis arbeitet unabhängig von V11, Cubrik und allen Börsenkonten.
Der lokale M11-Supervisor bleibt auf seine synthetischen Testreihen begrenzt.
Der neue Supervisor lab.py führt das Protokoll ausschließlich für V12.
Keine Orders, keine Zugangsdaten, keine automatische Übernahme von Ergebnissen.

## Betrieb

Der Workflow v12-research liest spot-discovery.json von paper-dashboard-data.
Er prüft stündlich zur Minute 17 bis zu 48 verifizierte OKX-Spotmärkte der
Ränge 101–1000 auf zwölf lückenlose, geschlossene 5-Minuten-Kerzen. Die
letzte vollständige UTC-Viertelstunde wird separat aggregiert. Verspätete
Läufe können Lücken zwischen den Stunden erzeugen. Das ist keine Garantie für
durchgehende Überwachung. Alternative CEX-/DEX-Marken bleiben rein diagnostisch.
Sie verwenden eigene Verbindungen und können keinen primären Kurs ersetzen.

Nur main schreibt per Fast-forward nach v12-data unter output/. Das dortige
index.html lässt sich lokal öffnen und über Bericht öffnen mit report.json laden.
Die zwei Dateien liegen auch im Actions-Artefakt v12-report. Die Git-Historie
archiviert die Eingabedaten, Rohtrades und stündlichen Scans. trials.jsonl
sammelt Versuche inkl. gesperrter Läufe. Ein abgebrochener Workflow ist nur
in Actions dokumentiert. Bei gesperrten Läufen sind ältere Rohdaten nur Archiv.
Ein STOP in scripts/v12 auf main oder output auf v12-data pausiert die
Simulation beim nächsten Lauf. Marktbeobachtung und V11 laufen getrennt.

## Festgelegtes Forschungsprotokoll

Um 01:17 UTC, beim ersten Lauf und manuellen oder Code-Starts werden 60 volle
UTC-Tage BTC-USDT-SWAP mit 15-Minuten-Kerzen geladen. 42 Tage Entwicklung,
18 Tage separater Test mit eigenem Startkapital 1.000 USDT, erneut mit
doppelten Kosten. Die rollierenden Fenster überlappen sich. Pro Tag entstehen
keine unabhängigen neuen Stichproben. Gebühren 5 bp und Slippage 2 bp je
Seite sind Modellwerte. Funding nach realisierten 8h-Raten, zum Eröffnungskurs
approximiert. Bei abweichendem Intervall oder Lücke wird die Serie verworfen.
Kontinuierliche Stückzahlen ohne Börsenrundung und ohne Orderbuchsimulation.

Ein Bruch des letzten abgeschlossenen 4h-Tiefs mit Schluss darüber in der
ersten bis dritten 15m-Kerze aktiviert Long. Short analog. Einstieg zum
nächsten Open. Stop 0,1 USDT hinter dem Extrem. Bei Mehrdeutigkeit Stop zuerst.
LS01 Long, LS02 beide Richtungen, LS03 zusätzlich EMA200 auf 15m, LS04
Volumen über dem Mittel der vorigen 20 Kerzen, LS05 je halb bei 1R/3R,
sonst Ziel 2R. LS06 nutzt ausschließlich unabhängige Bull- und Bear-Voten.
bull.json und bear.json getrennt prüfen lassen. Nur nach Herkunftsprüfung
beide Antwortlisten zusammen als responses.json hier per geprüftem Commit
bereitstellen. Fehlende Voten sperren die Wertung. Historische Meinungen
sind rückblickend. Keine automatische Agentenanbindung.

risk.allow prüft pro Konto geplantes Trade-Risiko 0,5 %, Gesamt 2,5 %,
Gruppe 1,5 %, Tagesverlust 3 %, Wochenverlust 6 %, Drawdown 10 %.
Im BTC-Vergleich läuft nur eine Position je Konto. Kurslücken und Funding
können den geplanten Verlust übersteigen. Das Modul verändert keine Fremdkonten.
Die Vorwärtskohorte für LS01–05 beginnt am ersten vollständigen UTC-Tag nach
der Aktivierung. Sie speichert täglich nur neue abgeschlossene Tage und prüft
alte Trades auf Abweichung. Änderungen an Regeln sperren die Fortschreibung.
Es handelt sich um nachträgliche Kerzensimulation ohne Ausführungsbestätigung.
Nur die fünf festen Regelvarianten werden verglichen. Kein automatischer
Strategiewechsel oder selbst erzeugter Code. Walk-forward auf Trainingsdaten,
Marktphasen und 1.000 Block-Bootstrap-Simulationen dienen der Diagnose.
Die Qualifikation erfordert zusätzlich eine unabhängige Prüfung und mindestens
30 Tage valide Vorwärtsdaten. Die Tabelle trifft keine Handelsentscheidung.

## Test

Im Repository python3 -m unittest discover -s scripts/v12 ausführen.
Für einen lokalen Test python3 scripts/v12/lab.py spot-discovery.json output --nightly
mit einer Kopie des veröffentlichten Snapshots in einem getrennten Arbeitsbereich.

## Erweiterung ab 20.12.2026

Die Obergrenze steigt von 48 auf 72 Stundenserien pro Lauf. Bei vollständigen
Ranglisten fragen wir bis zu zwei zusätzliche CoinGecko-Tickerseiten (2–4)
ab. Nur eindeutige aktuelle OKX-Spot-Zuordnungen werden für den jeweiligen
Lauf berücksichtigt. Bisherige verifizierte Märkte haben Vorrang.

LS07 verwendet für das Entwicklungsexperiment die unveränderte LS02-Logik.
Der letzte bestätigte Schlusskurs inklusive modellierter Einstiegsslippage
dient als Schätzung für den Einstieg. Mindestabstand zum Stop sind dreifache
Hin- und Rückkosten, also 42 bp. Ein Gap kann den tatsächlichen Abstand ändern.
Der Filter wird vor dem nächsten Open angewendet. Nur Training, keine Auswahl
für Holdout, Walk-forward oder Vorwärtskonten. Die Aufschlüsselung erklärt
abgeschlossene Trades anhand ihrer modellierten Fills. Negative Fundingkosten
sind Gutschriften. Der Vergleich der Gesamtkonten umfasst auch offene Positionen.

## LS07 bis LS10 und erweiterte Beobachtung

Dieser Abschnitt aktualisiert die vorherigen Grenzen. Bis zu 120 Märkte je
Lauf werden berücksichtigt. Bei fehlenden Rängen bleiben nur eindeutige
Zuordnungen für die Diagnose zugelassen. Konflikte bleiben ausgeschlossen.
Fehlende Ränge, veraltete Preise und fehlende Zeitreihen getrennt lesen.
Bei Überlast sind bis zu vier Plätze für zusätzliche Zuordnungen reserviert.

Die zweite Vorwärtsgruppe läuft ab dem nächsten vollständigen UTC-Tag nach
erfolgreicher Initialisierung mit je 1.000 simulierten USDT. Sie liest das
bisherige Vorwärtsarchiv und speichert eigene Ergebnisse in challengers.json.
Regeländerungen sperren die Fortschreibung. Keine Orderanbindung.
Die Auswertung erfolgt täglich im Rückblick auf abgeschlossene Kerzen.
LS07 ist die Kontrolle. Weiterhin kein Zugang zur bisherigen Holdout-Auswahl.
Die vier Regeln verwenden dieselbe 42-bp-Entscheidungsmaske. Im Trainingsstress
verdoppeln sich Gebühren und Slippage, die Maske bleibt gleich.

* LS08 verlangt am Signalschluss eine 24-Stunden-Rendite unter minus 1 %.
  Beide Richtungen bleiben erlaubt. Das Merkmal stammt aus der Entwicklung.
* LS09 simuliert einen passiven Einstieg zum tickgerundeten Signalschluss.
  Die nächste Kerze muss auf der passiven Seite eröffnen und das Limit
  strikt überschreiten bzw. unterschreiten. Verfall am Kerzenende.
  Auf der Eintrittskerze zählt nur der Stop. Einstieg 2 bp, kein modellierter
  Einstiegsschlupf. Keine Queue-, Teilfill- oder Orderbuchdaten.
* LS10 vergrößert den Abstand des ursprünglichen Stops um 0,5 Wilder-ATR(14)
  zum Signalschluss, auf ganze Ticks nach außen gerundet. Das Positionsrisiko
  bleibt auf geplant 0,5 % begrenzt.

Die 42-Tage-Entwicklungsdaten überlappen sich bei Folgeläufen. Keine
Hochrechnung und keine automatische Übernahme in laufende Strategien.

### LS11 bis LS14

Eigene Entwicklungskonten mit je 1.000 USDT über die ersten 42 Tage des
rollierenden Fensters. Keine Orders und keine Änderungen an den bisherigen
Konten oder an der Modellauswahl. Standard und doppelte Gebühren/Slippage
werden separat protokolliert. Alle Sätze sind Modellannahmen.

* LS11 kombiniert LS08 mit einem passiven Limit zum Signalschluss. Das
  Kerzenmodell LS11-OHLC bleibt als Vergleich sichtbar. LS11 rekonstruiert
  das BTC-USDT-SWAP-Buch aus öffentlichen OKX-Snapshots und Updates bis
  Signalschluss + 1 s. Der letzte Stand darf maximal 1 s alt sein.
  Sofort marktgängige Limits fallen aus. Nur ein späterer aggressiver
  Gegenhandel strikt jenseits des Limits vor Ende der nächsten Viertelstunde
  zählt als modellierter Vollumsatz. Es fehlen unsere Warteschlangenposition,
  Teilfüllungen und reale Latenz. Der Stop zählt vorsichtshalber auf der
  gesamten Einstiegskerze, das Ziel erst danach. Ausstiege bleiben Kerzenmodelle.
* LS12 verlangt für die simulierte Größe genügend Gegenseite zum sofortigen
  Ausstieg in fünf Stufen (0,01 BTC pro Kontrakt). Der Stopabstand muss
  mindestens sechsmal die Summe aus Maker 2 bp, Taker 5 bp, Schlupf 2 bp,
  vollem Spread und zusätzlichem VWAP-Abschlag betragen. Der Filter wird
  im Kostenstress neu berechnet. Das Buch ist eine Momentaufnahme.
* LS13 trennt Long und Short von LS08 mit Markteinstieg.
* LS14 vergleicht LS08 und LS07 für ETH und SOL mit eigener Kurshistorie,
  aktuellem Tick als Näherung und historischem Funding je Markt.

Der manuelle Workflow LS11 public depth reproduziert die 23 ursprünglichen
Kandidaten anhand der fixierten Datenrevision. Die Stichprobe stammt aus
[GitHub Actions](https://github.com/Achi1984/meridian/actions/runs/50640345030).
Die tägliche Aktualisierung liest zusätzlich höchstens einen fehlenden
UTC-Tag aus den OKX-Archiven (Modul 4 UTC und Modul 1 UTC+8). Bei Lücken
bleibt das Gesamtergebnis für L2 gesperrt. Abdeckung und Einzelentscheidungen
stehen in output/ls11.json und output/trades.json auf v12-data.

### LS15 bis LS25 · nur Entwicklung

Das Labor wertet ausschließlich die ersten 42 vollen UTC-Tage des Fensters
aus. Die bisherigen Vorwärtskonten und ihre Prüfsummen bleiben unverändert.
Keine Live-Ausführung, keine Parameterwahl am Prüfzeitraum. Alle Ergebnisse
sind explorativ. Verschachtelte Tagesfenster sind keine unabhängigen Tests.
Je Variante 1.000 simulierte USDT. Im Stress verdoppeln sich Gebühren und
Slippage, das historische Funding bleibt unverändert.

LS11-ref verwendet dieselben Orders und denselben Replay wie LS11. Die
Varianten ändern jeweils eine Bedingung, LS17 kombiniert zwei. Fehlende
Messwerte oder benötigte Bücher sperren das Gesamtergebnis. Bei null Trades
und keiner offenen Position bleibt das Nettofeld leer. In trades.json stehen
unter features die Einzelentscheidungen je Zeitstempel und unter comparison
die geschlossenen, weggefilterten Referenztrades als Anzahl und Nettosumme
sowie die Differenz der Konten einschließlich offener Positionen.

* LS15 zählt aggressive Käufe und Verkäufe der letzten abgeschlossenen
  BTC-Swap-Viertelstunde in 50 gleich großen Volumenabschnitten. Kein
  Einstieg bei VPIN über 0,30. LS16 verlangt mindestens 0,90 Bit Shannon-
  Entropie der signierten Ungleichgewichte mit Grenzen −0,5, 0 und +0,5.
  LS17 verlangt beides. Die Schwellen sind Testannahmen. Das Trade-Archiv
  wird nach Zeit und numerischer Trade-ID sortiert. Mindestens 50 Prints,
  keine Lücke über 60 Sekunden, Abgleich mit dem Kerzenvolumen in Kontrakten.
  flow.json hält geprüfte Fenster. Höchstens zwei fehlende UTC+8-Archive
  pro Nacht. Der separate Workflow V12 public tape sample reproduziert die
  Messwerte an den fixierten Zeitpunkten von ls11_evidence.json.
* LS18 prüft den Sweep als Gegenbewegung bei H unter 0,45. R/S über 256
  Logrenditen, Blockgrößen 8, 16, 32, 64. Ohne Schätzwert kein Einstieg.
* LS19 vergrößert den Stopabstand um eine halbe Parkinson-Standardabweichung
  über 14 Kerzen, nach außen auf Ticks gerundet. Ziel weiterhin 2R und
  geplantes Risiko höchstens 0,5 % pro Einstieg, Kurslücken vorbehalten.
* LS20 vergleicht den Amihud-Wert der letzten Stunde mit dem doppelten
  Median der vorhergehenden 24 Stunden. BTC-Umsatz näherungsweise aus
  Kontrakten × 0,01 BTC × Schlusskurs. Zusätzlich liefert der Scanner
  amihud_5m für elf Renditen aus zwölf Kerzen mit echtem Quotierungsumsatz.
  Das ist eine Diagnose, keine Prognose für die Ausführung einer Order.
* LS21 schätzt täglich aus 192 BTC-Logpreisen die Rückkehr zum Mittelwert.
  Zeitlimit zwei Halbwertszeiten. Kontrolle ohne dieses Limit unter
  diagnostics.control. LS22 verwendet 384 synchronisierte BTC/ETH-Kerzen,
  ein geschätztes Hedgeverhältnis und einen vereinfachten Engle-Granger-
  Filter ohne zusätzliche Verzögerungen. Kein Nachweis stabiler Kointegration.
  Beide Varianten steigen ab |z| 2 und unter 4 zum nächsten Open ein,
  schließen bei Rückkehr bis 0,5, Divergenz ab 4 oder nach 96 Kerzen.
  Stop je Leg 2 %. Beide Legs tragen Kosten und Funding.
* LS23–25 vergleichen LS07, LS08 und LS21 anhand täglicher Nettorenditen
  einschließlich offener Positionen. Alle vier Portfolios halten 14 Tage
  Cash. Equal gewichtet anschließend gleich. LS23 skaliert auf 1 % tägliche
  historische CVaR95 der Gleichgewichtung, LS24 nutzt ein Viertel des
  empirischen Kelly-Anteils mit maximal 25 % je Strategie, LS25 verwendet
  32 gekoppelte Bayesian-Bootstrap-Ziehungen mit Drawdown-Abzug, Cash und
  maximal 40 % je Strategie. LS24/25 brauchen fünf aktive Tage je Strategie.
  Kurze Stichprobe, keine weiteren Umschichtungskosten, Drawdown nur auf
  Tagesbasis. Virtuelle Gewichte haben keinen Zugriff auf Paperkonten.

Offline prüfen mit `python3 -m unittest discover -s scripts/v12`.

Die 23 archivierten Messfenster in flow_evidence.json stammen aus
[GitHub Actions 50642249730](https://github.com/Achi1984/meridian/actions/runs/50642249730).
Sie werden nur bei gleicher Signalzeit und passendem Kontraktvolumen genutzt.
Der manuelle Workflow kann diese Daten erneut lesen. 1.938.356 Einzeltrades
sind Messwerte, die Anzahl unabhängiger Strategieentscheidungen ist wesentlich
kleiner. Die feste Entwicklungsstichprobe vom 21.10. bis 01.12.2026 UTC
einschließlich ergab 12 abgeschlossene LS11-Trades. Kein Nachjustieren der
Grenzwerte anhand dieses Ergebnisses.
