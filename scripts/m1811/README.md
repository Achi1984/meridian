# M18.11–20 · Geschwindigkeit und Beschleunigung der Marktbreite

Isolierte Forschung nach #2551 auf #2550, unabhängig geprüfte Rechenregeln aus #2553. Keine Freigabe. Datum Europe/Vienna vor Zugriff prüfen, ab dem 01.01.2027 ohne Auswertung stoppen. Datenstand vor Dezember 2026. Keine Aktivierung des Sammlers und keine Anbindung an Orders oder Konten.

## Reproduktion im Entwurf

Python 3.12 mit pandas und NumPy. Aus dem Ordner scripts/m1811 ausführen.

    python -m unittest -q
    OPENBLAS_NUM_THREADS=2 python check.py

check.py wiederholt alle 280 Kontraste und alle 100.000 Blockziehungen je Zeitraum aus weekly0.csv und weekly1.csv. Die Spalten beginnen mit Fensterlänge, Seite, Ebene und Merkmal. Je Kontrast folgen Summe und Anzahl der positiven Gruppe, dann der Vergleichsgruppe. Für Konten sind dies die Gewinne je Einstiegswoche und Eins, jeweils für Regel und Basis. Kein Rückschluss auf Kontoguthaben aus den Summen mehrerer Spalten. Für die zusätzliche Gegenprüfung die Referenz aus #2553, Commit 7443ce7202974d5aa5509d3501f44f8a35cea50a, in den Python-Pfad aufnehmen.

    PYTHONPATH=../m1811_reference python check.py --claude

Keine unabhängige Prüfung der Rohkurse oder Kontoführung durch Claude. Die Referenz verwendet rationale Zahlen für alle Phasengrenzen. Sie prüft auch die Holm-Korrektur einschließlich unbrauchbarer Tests. Leere Gruppen, weniger als zehn belegte Wochen auf einer Seite, fehlende Variation der Bootstrap-Statistik oder weniger als 99 % verwertbare Ziehungen ergeben p=1. Zirkuläre Vierwochenblöcke einschließlich Leerwochen, Seed 1811 plus Periodenindex. Zweiseitiger Test auf die zentrierte Statistik. 95-%-Intervalle punktweise. Account-Bootstrap über zugeordnete Einstiegswochen ohne erneute Positionsvergabe innerhalb jeder Ziehung. Gemeinsame Holm-Korrektur über 280 Vergleiche. Keine getrennte Auswahl der besten Regel.

## Forschungsdesign

- Eingefrorene Binance-M13.44-Stichprobe mit 15.127 gepaarten Long- und Short-Ereignissen. Mindestens 20 % Rückgang in 30 Tagen. Historisches Top-200-Universum nach USDT-Umsatz an D−8 bis D−2, bisherige Ausschlüsse und Abstand von sechs Tagen je Coin vor Begrenzung auf Rang 31–200. Frühere Signale später delisteter Coins bleiben enthalten. Übernommen werden die Grenzen von #2550 einschließlich Ausschluss von 1.290 Ereignissen ohne Betahistorie und 151 unvollständigen Pfaden. Mögliche Verzerrung bei Handelsende.
- T ist 00 UTC am Vortag von D. Für 1, 4, 12, 24 und 72 Stunden getrennt drei unmittelbar aufeinanderfolgende Kursänderungen bis T. Positiv bedeutet strikt größer null. Gleicher Korb innerhalb aller drei Änderungen, mindestens 90 % der an D historischen Korbgröße. Für die ersten drei Fenster stündliche Binance-USD-M-Eröffnungen, bei Lücken die entsprechende Eröffnung im Minutenarchiv. Für 24/72 Stunden Tagesarchive. Bei fehlender Messung im Konto wie Basis, in Signalvergleichen der betroffenen Merkmale ausgelassen. Marktzeiten sind keine Belege für damalige Übertragungslatenzen.
- Geschwindigkeit = (B0 − B1)/h, Beschleunigung = (B0 − 2 B1 + B2)/h². B0 ist der jüngste Anteil, jeweils als Dezimalzahl. In dieser Reihenfolge gilt panic bei B0 ≤ 20 % und Rückgang, onset beim Unterschreiten von 50 %, decline bei weiterer Abnahme unterhalb 50 %, stabilize bei zwei Anteilen unterhalb 50 % und keinem Rückgang, recovery beim Wiedererreichen von 50 %, sonst other. Long nur recovery mit positiver Beschleunigung. Short nur onset oder decline mit negativer Beschleunigung. Pause bei panic oder stabilize für beide Seiten, kein Eingriff in offene Positionen.
- Umsatzwachstum des gesamten Altcoin-Korbs über die jüngsten beiden Fenster mit denselben verfügbaren Mitgliedern und mindestens 90 % Umsatzabdeckung. Rotation als Veränderung des Anteils am Umsatz einschließlich BTC und ETH. Kein direkter Kapitalfluss. BTC, ETH und lead sind Veränderungen der einfachen h-Renditen bzw. der relativen Rendite ETH minus BTC. Keine Behauptung kausaler Führung.
- Fundingrate bis T minus letzte Rate bis T−h, jeweils höchstens 8 h alt. Eine Rate kann für beide Zeitpunkte gelten. OI als relative Veränderung der Kontraktzahl, nur in der aus #2550 bekannten OI-Kohorte. Bei vier Fällen fünf Minuten früher an beiden Enden. Fehlende Werte nie mit null ersetzt. Tatsächliche Fundingzahlungen im M13-Minutenpfad sind von diesem Indikator getrennt.
- Liquidationen nur BTC und ETH aus Tardis Binance Futures am Monatsersten. Beide aufeinanderfolgenden Fenster müssen vollständig im Archiv liegen. Nur Meldungen vor dem Intervallende nach Ereignis- und Empfangszeit, beide Symbole je Fenster, keine Nullpreistage. Damit keine 24- oder 72-Stunden-Paare. Zunahme des gemeldeten USDT-Volumens und kein Anspruch auf Vollerhebung.
- OsirisTrader Basic. Der importierte Node-Sammler aus #2541, Commit e43c8b5a202016267ffc5e8047305cce7c699a80, lässt den ersten Lauf am 26.12.2026 zu. Stichtage enden am 23.11.2026. osiris.mjs ruft die unveränderten Funktionen allowed und classify auf, ohne collect zu starten. 30 Paare und null zulässige Zeitüberschneidungen. Kein Zugriff auf Produktionsdaten oder Rückdatieren von OS01/02. Bei lokal vorliegender Originaldatei aus #2541 ist der Test mit node osiris.mjs ../osiris/collector.mjs wiederholbar.

## Ergebnisse lesen

block 0 steht für 01.12.2021–25.12.2023, block 1 für 01.01.2024–24.11.2026. h misst die Merkmalsdauer, keine Haltedauer. tests.csv enthält für signal die Renditedifferenz je Nominal, für account die mittlere USDT-Differenz je Kalenderwoche gegenüber der Basis. n1 und n0 sind Fall- bzw. Wochenzahlen. Für einzelne Merkmale wird positiv gegen nicht positiv verglichen, für direction und keep zugelassen gegen ausgelassen. Leere Felder sind unbekannt. Die Untergruppen in stages.csv und bands.csv sind deskriptiv. Bänder 0 bis 3 entsprechen den Rängen 31–50, 51–100, 101–150 und 151–200. Die Angabe ended in coverage.csv meint eine vorzeitig endende Tagesreihe und beweist allein kein Delisting.

results.csv enthält den Vergleich der simulierten Konten. s=1 Long, −1 Short. rule=0 unverändert, 1 Richtung, 2 Pause. Keine Kombination. Einzelne Konten starten mit 1.000 USDT, drei Plätze alphabetisch, 100 USDT Nominalgrenze, 0,5 % Stopprisiko je Position und 1,5 % gesamt. Risikoreduktion bei 5 und 10 % Rückgang, Tagesstopp 3 %, Gesamtstopp 15 %. Unveränderte Minutenausführung bis 120 Stunden mit Stopps, Teilgewinn und nachgezogener Sicherung aus M13.44. Gebühr, Spread und Markteinfluss bei cost=2 verdoppelt, Funding unverändert. Konten neu simuliert. dd ist der maximale Rückgang als Anteil. fallback zählt Buchungen bei nicht ausreichender Breitenmessung. no5w und no10 entfernen nachträglich die besten fünf positiven Einstiegswochen oder zehn positiven Einzelgewinne. both entfernt die Vereinigung ohne Neubelegung.

bybit.csv und byphase.csv enthalten eine getrennte Journaldiagnose der 195 identischen Einstiege je Listing-Strategie aus #2521, Commit 8231cd656381e705ec17ac586319fb4553c79b5d. 188 Short und sieben Long. Vier Plätze, 250 USDT, unveränderte historische Buchungen, pauschales Funding. Die zweite Periode endet im Dezember 2025. Richtung und Pause betrachten die vorhandenen Buchungen mit ausgeschlossenen Trades als Cash. Keine Neuberechnung freier Plätze oder des Bybit-Kontos. Doppelte Kosten aus dem ursprünglichen Gesamtlauf +280,30 USDT für M15.70 und +391,07 für M15.71. Keine Übertragung auf die neuen Filter. Das Originalarchiv bleibt für den vollständigen Replay gesperrt durch HTTP 403.

## Optionaler kompletter lokaler Replay

Die großen Kursarchive sind nicht im Repository. Erforderlich sind die vertrauenswürdigen M13.44-Pfade ../v44/meta und ../v44/series, events18.csv, account_results.csv und die Eingaben aus der historischen Aufbereitung. Keine fremden Binärdateien verwenden. Das Quellverzeichnis ../m18 aus #2550 enthält die unveränderte Kontomaschine. Der Lauf erzeugt lokale Resultate in einem separaten Scratch-Verzeichnis. Zuerst bash replay.sh, danach python stats.py.

- ../h18/inputs.csv enthält day,c,rank,h,p0,p1,p2,p3,v0,v1. rank 0 für BTCUSDT und ETHUSDT. p0 bis p3 entsprechen T bis T−3h, v0 und v1 sind quotierte USDT-Umsätze der letzten beiden Intervalle. Datenquelle data.binance.vision/data/futures/um/monthly/klines.
- ../s18/extra.csv enthält id,h,funding,oi. Quellen data.binance.vision/data/futures/um/monthly/fundingRate und daily/metrics.
- ../l18/liq.csv enthält day,h,liq als Differenz des Liquidationsnominals. Quelle datasets.tardis.dev/v1/binance-futures/liquidations.
- ../m18m15/trades.csv enthält strategy,day,coin,pnl und wird gegen beide ledger_70.csv und ledger_71.csv geprüft.

## Kontrollen der Daten und Positionsgrößen

Die Tages- und Stundenaufbereitung umfasst 1.489 verschiedene Einstiegstage der beiden Studien. 15.276 Monatsarchive gelesen. Die 25 fehlenden Archive betrafen keine benötigten Intraday-Intervalle. Bei 5.791.125 Vergleichen mit Minuteneröffnungen wurden 1.754 Konflikte festgestellt und als unbekannt behandelt. Eine zusätzliche Abweichung zur Tageseröffnung. 7.442 gültige Tages-Fenster-Kombinationen und drei Ausfälle. Der archivierte Eingabestand inputs.csv trägt SHA-256 1002019b6cfb1abe1f62fb4968f366b4e65c1ac8e8b0fab0650d853c6f0eb66a. decisions.csv enthält die Zählwerte für die unabhängige Referenzprüfung. Die Rohquellen wurden nicht veröffentlicht.

Qualitativ wichtig ist der Unterschied zwischen der Neuberechnung und der isolierten Gebührenwirkung. python quantities.py berechnet aus dem lokalen Journal den zusätzlichen Kostenabzug bei unveränderten Mengen, sofern die Ausstiege des Basiskostenlaufs den Einzelpfaden entsprechen. sizes.csv dokumentiert die Überschneidung. Bei der 4h-Pause für Shorts 2021–23 sind alle 300 Trades identisch und alle 300 Mengen unterschiedlich. Bei unveränderten Mengen sinkt das Ergebnis von +85,76 auf +49,60 USDT. Mit neu berechneten Mengen ergibt sich +92,13 USDT. Diese Diagnose ist kein zusätzlicher Handelstest.

## Buchungsabgleich

python reconcile.py stellt für jede Pausenrechnung die Differenz zur Basis aus vier überschneidungsfreien Beiträgen in bridge.csv dar. Direct ist der negative Gewinn der unmittelbar gesperrten Basisbuchungen. Lost ist der negative Gewinn der übrigen entfallenen Basisbuchungen. New erfasst den Gewinn ausschließlich neuer Trades. Shared ist die Ergebnisänderung bei identischen Signal-IDs. Positive Zahlen erhöhen die Differenz. Die vier Beiträge sind eine nachträgliche Buchungsidentität ohne weitere Tests. Sie erlauben keine kausale Zuordnung zu einzelnen Kontogrenzen.
