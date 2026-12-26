# M18.22 · Häufung von Altcoin-Signalen

Isolierte Forschung auf #2558 nach Vorabplan #2559. Kein Merge, keine Handelsfreigabe. Datum Europe/Vienna vor Zugriff prüfen und ab 01.01.2027 ohne Auswertung stoppen. Keine Daten aus 2027.

## Entscheidung

Die Anzahl der Signale rechtfertigt keine pauschale Pause. Pro Verdopplung von N fällt die durchschnittliche Short-Rendite je gleich gewichtetem Einstiegstag um 0,55 Prozentpunkte früh und 0,01 spät. Bei Long beträgt die Änderung +0,56 und −0,02 Punkte. Alle vier Holm-p-Werte betragen 1. Bei mindestens zehn Signalen wechseln die Short-Tagesmittel von −1,16 auf +0,69 Prozent. Früh 01.12.2021–25.12.2023, spät 01.01.2024–24.11.2026.

| Short in USDT | Früh | Spät | 2× früh | 2× spät | Ohne beide früh | Ohne beide spät |
|---|---:|---:|---:|---:|---:|---:|
| M13.44 | 76,89 | 71,81 | −24,85 | 22,42 | −103,95 | −162,29 |
| Nur einzeln | 49,01 | 6,76 | 37,92 | −1,15 | −37,34 | −53,96 |
| Nur Kursgruppen | −31,86 | 60,87 | −44,42 | −2,39 | −135,69 | −77,36 |
| Nur Marktwellen | −46,19 | 229,73 | −52,87 | 185,53 | −143,70 | 0,99 |
| Pause ab vier | 52,69 | −38,52 | 30,62 | −48,28 | −70,72 | −107,82 |

„Ohne beide“ entfernt bei normalen Kosten die Vereinigung der fünf besten positiven Einstiegswochen und zehn besten positiven Trades ohne Neubelegung. Bei Marktwellen stammen im späteren Zeitraum 209,49 USDT aus der Seitwärtsphase. Bei doppelten Kosten und gemeinsamer Entfernung bleiben −21,47 USDT. Alle zehn Long-Konten mit einfachen Kosten verlieren. Im späteren Bärenmarkt erlaubt die Pausenvariante nur zwei Short-Buchungen.

## Ein Zusatzbefund mit begrenzter Übertragbarkeit

Wenn sich die ETH-Rendite relativ zur BTC-Rendite verbessert, beträgt der Abstand der späteren Short-Tagesmittel +1,500 Prozentpunkte bei normalen und +1,503 bei doppelten Kosten. Punktweises 95-Prozent-Intervall für normale Kosten +0,788 bis +2,252. Jeweils p = 6 / 100001 und Holm-p = 0,02112. Dieselben Daten liefern beide Treffer. Kein weiterer Test besteht die Korrektur. Früh nur +0,052 Punkte, Holm-p 1. Die zeitliche Übertragbarkeit ist offen. Unterschied zwischen Tagesmitteln vor Platzvergabe, kein Kontoergebnis. Kein neuer Filter. lead.csv zerlegt die Gruppen nachträglich zur Kontrolle der Extremgewinne, ohne zusätzliche Tests.

Am Stichtag T = D−1 00 UTC wird die Differenz ETH minus BTC der einfachen Renditen von T−24h bis T mit der Differenz des vorherigen 24h-Fensters verglichen. Eine Zunahme bedeutet nicht zwingend eine positive Renditedifferenz. Alle 1.465 Vergleiche unabhängig gegen Tageseröffnungen kontrolliert. Der Lead-Indikator beschreibt eine relative Veränderung, keine kausale Führung.

## Signalbildung und Grenzen

Binance USD-M wie M13.44. Rückgang mindestens 20 Prozent in 30 Tagen bis D−1. Historischer Top-200-Korb nach Umsatz D−8 bis D−2, bisherige Ausschlüsse und sechs Tage Abstand je Symbol vor Beschränkung auf Rang 31–200. Später delistete Coins enthalten. N zählt um D 00 UTC sämtliche 16.568 erzeugten Ereignisse an 1.528 Tagen vor nachträglichen Ausschlüssen. Bei 1.290 fehlt die Betahistorie der Vorgängerstudie und bei 151 der Verlauf. Konten und Renditen verwenden die unveränderten 15.127 verbleibenden Ereignisse an 1.465 Tagen. Nur 147 von 199 Tagen mit einem Signal bleiben. Die Zusammensetzung kann dadurch verzerrt sein. Die Tagesklassifikation richtet sich immer nach dem ursprünglichen N.

Bereits die Basis setzt eine beobachtete Eröffnung am Tag D voraus. timing.py kontrolliert die Kandidatenzahl unmittelbar vor Kenntnis des Eröffnungskurses bei unveränderter Historie bis D−1. Es gäbe 14 zusätzliche Kandidaten an zehn ausgewerteten Tagen, davon einmal einen Wechsel über die Pausengrenze. Eine Beobachtung und Ausführung zum selben Eröffnungskurs ist eine Simulationsannahme. Keine garantierte Echtzeitverfügbarkeit.

- N=1 bezeichnet ein einzelnes qualifiziertes Signal. Mehr als drei Signale bei höchstens 20 Prozent steigenden historischen Altcoins über 24 Stunden bis T gelten vorrangig als Marktwelle. Übrige korrelierte Gruppen erfordern mindestens zwei verbundene Coins und mindestens die Hälfte von N in einer zusammenhängenden Komponente. Positive Pearson-Korrelation ≥0,70 auf 30 einfachen Tagesrenditen bis T. Indirekte Verbindungen zählen. Fehlende Daten bleiben separat. Die übrigen Tage gelten als gemischt.
- Eine tatsächliche Branchenzuordnung bleibt offen. Die statischen MR06-Körbe aus #2207 und der Snapshot #1634 sind jünger als der letzte historische Einstieg. Korrelationsgruppen können allgemeine Markteinflüsse abbilden.
- BTC-Phase bei Eintritt nach 30-Tage-Rendite bis T. 1 Bulle ab +10 Prozent, 2 Bär bis −10 Prozent, 3 seitwärts. Phase 0 gesamt. Zusätzliche Breitenzustände aus #2554 im 24-Stunden-Fenster unter stage. Tage ohne Messwert fehlen im betreffenden Kontrast.
- Breite, Umsatz des Altcoin-Korbs, Umsatzanteil relativ zum Korb inklusive BTC und ETH und Renditeveränderungen wie #2554. Zeitliche Konzentration vergleicht N mit der Summe der sechs Vortage desselben Zeitraums. Die mittlere Korrelation umfasst sämtliche Paare des Tages. Fehlende Paarwerte führen zur Auslassung dieses Kontrasts.
- Funding und relative Veränderung der offenen Kontrakte als Mittel der verfügbaren Einzeländerungen an T gegenüber T−24h. Letzte Fundingrate höchstens acht Stunden alt, sämtliche auswertbaren Ereignisse abgedeckt. OI nur 4.646 Signale, vier Messpaare fünf Minuten früher. Tardis-Liquidationen BTC/ETH in zwei 12h-Fenstern bis T nur für 44 Tage wegen beschränkter Archive. Keine Hochrechnung oder Nullauffüllung.
- Konten zu 1.000 USDT, drei alphabetisch vergebene Plätze, höchstens 100 USDT Nominal je Position, maximal 0,5 Prozent Stopprisiko je Position und 1,5 Prozent insgesamt. Korrelation absolut ab 0,70 oder unbekannt blockiert. Halbes/Viertelrisiko ab 5/10 Prozent Rückgang. Tagesstopp 3 Prozent und Gesamtstopp 15 Prozent. Historisches Funding, Minutenausstiege mit Stopp, Teilverkauf und Gewinnsicherung bis 120h. 2× verdoppelt die Handelskostenrate bei Neuberechnung. Funding und 0,5 Prozent Zwangsabschlag bleiben wie im Vorläufer. Pausen betreffen nur neue Trades. Durchlaufende Konten je Zeit und Seite, Phasenbeiträge nach Eintritt.

## Tabellen und Reproduktion

b 0 früh und 1 spät, s −1 Short und 1 Long, c 1 und 2 Kostenstufe. rules 0 Basis, 1 einzeln, 2 Kursgruppe, 3 Marktwelle, 4 Pause bei N>3. Ergebnisse in results.csv in USDT, Drawdown dd als Anteil ausschließlich auf Gesamtkontoebene. weights.csv enthält Renditen in Dezimalform bei gleich gewichtetem Signal oder Einstiegstag, jeweils gleiches summiertes Nominal innerhalb der Teilmenge. Keine simultane Kontosimulation dieser beiden Referenzen. Bei Entfernung der Extremgewinne bleiben ursprüngliche Gewichte fix. Jede Teilmenge wird separat bereinigt, daher keine Addition über Phasen. coverage.csv enthält den Vergleich der Eingangsstichprobe und der auswertbaren Fälle.

panel.csv enthält historische Tagesaggregate. S, L, S2, L2 sind gemittelte Nettoeinzelrenditen. S_0 bis L2_4 sind gebuchte Nettoergebnisse nach Eintrittstag und Regel. size ist die auswertbare Anzahl. tests.csv enthält 352 zweiseitige, zentrierte Tests. 32 mit unter zehn aktiv belegten Wochen je Gruppe erhalten p = 1. Signaltests in Dezimalrenditen, Kontotests als USDT-Differenz zur Basis pro Kalenderwoche. Gemeinsame Holm-Korrektur über diese Studie. 100.000 gepaarte zirkuläre Ziehungen von Vier-Wochen-Blöcken einschließlich Leerwochen je Zeitraum. Punktweise Intervalle, keine Neusimulation der Platzvergabe über umsortierte Wochen. Frühere Forschungen nutzten dieselben Daten. Die Korrektur deckt frühere Studien nicht ab.

Aus scripts/m1822 mit NumPy und pandas. Die ersten beiden Befehle verwenden nur Dateien des Entwurfs.

    OPENBLAS_NUM_THREADS=2 python inference.py --check
    python verify.py

Für vollständige Reproduktion zusätzlich die lokal vorliegenden historischen Eingaben ../v44/{events.csv,events18.csv,x,meta,series,account_results.csv,src}, ../m1811/{market.csv,1/ledger18.csv}, ../s18/extra.csv und ../l18/liq.csv. Keine Roharchive im Entwurf. graph_check.py benötigt SciPy.

    python features.py
    python prepare.py
    g++ -O3 -ffp-contract=off account.cpp -o account
    ./account > accounts.csv
    python panels.py
    OPENBLAS_NUM_THREADS=2 python inference.py
    python timing.py
    python audit.py
    python graph_check.py
    PYTHONPATH=../m1822_reference python crosscheck.py

Alle acht Basisaggregate und 4.258 Basisbuchungen reproduziert. Alle 352 Punktschätzer separat verglichen. verify.py repliziert beide signifikanten Tests mit direkt gezogenen Wochenindizes. Stand der lokalen SHA-256-Prüfsummen

    b82f22d518adbc81a24ef36b2768e8c419a7457cf8cb73a8ab88a6a46ba3c857  events.csv
    b7e2d9ecfda55c730de8b3a77d3e0425b11ecf2d84e185fff6e4ddb173a9643b  events18.csv
    2add985bbdb120d080aca44d6dd893006064418adebade53fe2c338d793bd2e7  panel.csv

## Unabhängige Gegenprüfung

Claude #2563 (3040cb908eba648ccb0c2058ae0a7d8f79c8f163) besteht 13 Tests und bestätigt 64 Steigungs- und Gewichtsschätzungen sowie 352 Holm-Werte. Bei N=2 zählt die erste Referenz zwei unverbundene Einzelcoins fälschlich als Gruppe. Das betrifft 98 Tage. Die Vorabregel aus #2559 bleibt unverändert. Die zweite unabhängige Claude-Referenz #2566 (23bba14637bacc0a6019777d1c10eb8431a07f39) verwendet die tatsächlichen Kanten und besteht 13 weitere Tests. Bei separater Berechnung der Korrelationen stimmen alle 1.465 Tagesklassifikationen überein. Claude hat weder vollständige Roharchive noch Kontopfade eigenständig reproduziert.

    PYTHONPATH=../m1822_edge python graph_check.py --claude
