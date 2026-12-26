# M18.23 · Relative ETH-Rendite und Altcoin-Shorts

Isolierter Forschungsentwurf auf #2567. Vorabplan #2570 und unabhängige Claude-Formelprüfung #2572. Keine Handelsfreigabe. Datum Europe/Vienna vor Zugriff prüfen und ab 01.01.2027 ohne Auswertung stoppen. Keine Daten aus 2027. Kein Merge oder Betriebseingriff.

## Ergebnis

Kein belastbarer Kontovorteil in beiden Zeiträumen. Das unveränderte Signal trennt gleich gewichtete Einstiegstage in der späteren Stichprobe. Dasselbe Datenmaterial diente bereits zur Entdeckung. Die Einzelgewichtung, gefilterte Kontogewinne und Vergleiche gegen die jeweilige Basis überstehen die gemeinsame Korrektur nicht.

| Konto mit Signal in USDT | Früh | Spät | 2× früh | 2× spät | 2× ohne beide früh | 2× ohne beide spät |
|---|---:|---:|---:|---:|---:|---:|
| Ohne Hedge | 65,12 | 316,02 | 20,95 | 249,96 | −102,63 | 54,53 |
| BTC | −8,13 | 133,20 | −46,16 | 68,20 | −87,55 | −28,37 |
| ETH | −51,43 | 97,40 | −60,56 | 33,94 | −97,44 | −65,78 |

Früh 01.12.2021–25.12.2023, spät 01.01.2024–24.11.2026. Ungehedgte Basis +76,89 und +71,81 bei einfachen Kosten. Der Filter ändert die Ergebnisse um −11,77 bzw. +244,21. Spät tragen die Ränge 151–200 davon +249,02 bei, die restlichen Gruppen zusammen −4,81. Die Ranggruppen sind nachträgliche Beiträge im fortlaufenden Konto. Ein Ausschluss ganzer Gruppen wäre eine andere Simulation.

Spät bleiben nach beiden Extremgewinnentnahmen ungehedgt bei normalen Kosten +107,72 und früh −75,28. 328 neu belegte Plätze tragen spät +189,89 zum Kontounterschied bei. 359 explizit ausgeschlossene Buchungen tragen +48,62 bei. Weitere entfallene Trades und Größenänderungen erklären den Rest. Die Gruppierung nach Signal-IDs in bridge.csv beschreibt eine Buchungsidentität.

## Einordnung des Zusammenhangs

Z ist die Veränderung des einfachen Renditeabstands ETH minus BTC in zwei aufeinanderfolgenden 24-Stunden-Fenstern bis D−1 00 UTC für Eintritt D 00 UTC. Z > 0 wird gegen Z ≤ 0 geprüft. Die Regel kann bei sinkenden Renditen beider Coins gelten. Eine Verbesserung muss weder ETH-Käufe noch einen positiven ETH/BTC-Kursverlauf bedeuten.

Früh +0,052 Prozentpunkte im Tagesvergleich, spät +1,500 bei einfachen und +1,503 bei doppelten Kosten. Holm-p spät 0,02528 und 0,02219. Spät nur +0,898 Prozentpunkte bei Gleichgewichtung der Einzelsignale und Holm-p 1. Die vor dem Einstieg bekannte ETH-Rendite ist Teil der Definition. Ihr Befund in beiden Perioden sowie der vorherige Altcoin-Return spät sind die weiteren drei Treffer der 320 Tests. Sie belegen keine Vorhersage. Sämtliche Kontotests verfehlen die gemeinsame Schwelle von 5 Prozent.

Die Altcoins verloren im letzten bekannten 24h-Fenster spät mit Signal im Tagesmittel 0,79 Prozent gegenüber 2,94 Prozent ohne. Nach D liegen die Rohkursrenditen über 120 Stunden bei −1,35 bzw. +0,18 Prozent. Binnen 24 Stunden erreichen 7,05 bzw. 9,77 Prozent die anfängliche Short-Stoppdistanz. Diese späteren Veränderungen sind nach Holm ungesichert. Das Muster passt zu erneuter Schwäche nach vorübergehend geringerem Verkaufsdruck. Der Umsatzanteil liefert keinen belastbaren Nachweis einer Kapitalrotation. Auch ohne vorherige Gegenbewegung bleibt der Unterschied sichtbar. Mit BTC- bzw. ETH-Absicherung sinkt der Tagesabstand auf +0,52 bzw. +0,55 Prozentpunkte. Ein Teil der Verringerung ist Folge des geringeren Altcoin-Nominals. parts.csv trennt diesen Effekt vom Beitrag des Hedges. Eine eindeutige kausale Erklärung ist nicht möglich.

## Konten und Absicherung

Binance USD-M wie M13.44. Rückgang mindestens 20 Prozent in 30 Tagen bis D−1. Historischer Top-200-Korb nach Umsatz D−8 bis D−2 und ursprüngliche Ausschlüsse mit sechs Tagen Abstand je Symbol vor Beschränkung auf Ränge 31–200. Inklusive später delisteter Coins. Von 16.568 Signalen entfallen 1.290 wegen fehlender Betahistorie und 151 wegen unvollständiger Pfade. Auslaufende Kontrakte können unterrepräsentiert sein. Voraussetzung bleibt der beobachtete Eröffnungskurs am Eintrittstag. Die reale Ausführbarkeit genau zu diesem Kurs ist ungeprüft.

Je Konto 1.000 USDT, drei alphabetisch vergebene Plätze, höchstens 100 USDT Bruttonominal pro Platz, 50 Prozent Margin. Absolute Altcoin-Korrelation ab 0,70 oder unbekannt blockiert. Risikoreserve 0,5 Prozent je Platz und 1,5 Prozent gesamt, halbe oder viertel Größe ab 5 oder 10 Prozent Rückgang. Tagesstopp 3 Prozent, Gesamtstopp 15 Prozent. Originale Minutenpfade mit Stopp, Teilverkauf, nachgezogener Sicherung und höchstens 120 Stunden. Doppelte Handelskosten mit kompletter Neuberechnung, Finanzierung und Zwangsabschlag 0,5 Prozent unverändert.

Univariates historisches Beta je Coin zu BTC oder ETH aus täglichen Logrenditen D−60 bis D−31. Nominal des Altcoin-Shorts A, Gegenposition A mal Beta und Bruttonominal A mal (1 + Betrag des Betas). Bei 531 BTC- und 468 ETH-Fällen ist das Beta negativ. Dann ist auch der Anker short. Keine nachträgliche Kappung. Jedes Bein hat dieselbe prozentuale Risikoreserve wie der Altcoin zuzüglich seiner Handelskosten. Dies garantiert keinen gleichen realisierten Verlust. Hedge folgt dem Altcoin proportional bei Teil- und Schlussausstieg, ohne zusätzlichen Einzelstopp. Keine Verrechnung von Ankern verschiedener Plätze. Die Kurse der Anker werden zum zeitgleichen Minuten-Open angesetzt, jeweils mit eigenem Funding und Kosten.

Je Symbol 74 flache Anker-Minuten am 28.10.2024 von 20:00 bis 21:13 UTC. Die Minutenöffnung um 21:00 weicht vom Stundenarchiv ab. Ursprüngliche Minutenpreise blieben erhalten. Kein Teil- oder Schlussausstieg fällt hinein. Intraday-Bewertung bleibt eingeschränkt. impact.csv weist alle Positionen mit potenziell überlappendem Eintrittsfenster aus.

## Dateien

b 0 früh, 1 spät. hedge 0 ohne, 1 BTC, 2 ETH. c 1 und 2 Kostenstufe. rule 0 Basis und 1 Filter. yes 1 bedeutet Z > 0. seg all gesamt, r0–r3 Ränge 31–50, 51–100, 101–150, 151–200, p1–p3 Bulle ab BTC +10 Prozent, Bär bis −10 Prozent, sonst seitwärts über 30 Tage. Keine Neustarts nach Teilgruppen.

- results.csv enthält Netto in USDT, DD als Anteil auf Gesamtkontoebene, no5 ohne fünf beste positive Einstiegswochen, no10 ohne zehn beste positive Trades, both ohne die Vereinigung. Keine Neubelegung. Je angezeigter Teilmenge separat entfernt, bereinigte Teilgruppen sind nicht additiv.
- weights.csv enthält dezimale Nettoeinzelrenditen pro Bruttonominal, bei signal alle Fälle gleich und bei day die Tagesmittel gleich gewichtet. Gewichte bei Entfernung positiver Extrembeiträge eingefroren.
- context_groups.csv ist deskriptiv. impulse nach Vorzeichen der Renditeänderungen, sign nach Renditen, reversal positiver Altcoin-Tag nach negativem Tag, marketflag mindestens hälftige Erklärung des 30-Tage-Verlusts durch das eingefrorene gemeinsame Betamodell. rot bedeutet steigender Altcoin-Umsatzanteil gegenüber BTC und ETH. squeeze bezeichnet negatives Funding und steigendes OI, kein tatsächliches Liquidationsereignis. OI nur 4.646 Signale. liqrise aus gemeldeten BTC-/ETH-Liquidationen über 12h auf nur 44 Tagen. Ein Datum kann in mehreren coinspezifischen Teilgruppen erscheinen.
- tests.csv enthält 320 zentrierte zweiseitige Vergleiche mit gemeinsamer Holm-Korrektur. Je Zeitraum 100.000 gepaarte zirkuläre Ziehungen von Vier-Wochen-Blöcken inklusive Leerwochen. Punktweise Intervalle, unter zehn aktiven Wochen je Gruppe oder unbrauchbar p=1. Kein Neuaufbau des Kontos in umsortierten Wochen. USDT je Kalenderwoche bei difference und profit. Übrige Kennzahlen dezimal. hit misst die Berührung der initialen Short-Stoppdistanz durch ein Minutenhoch binnen 24 Stunden, unabhängig von Teilgewinnen. raw1, raw24, raw120 sind spätere unbereinigte Kursrenditen und keine Einstiegsinformationen.

## Reproduktion

Aus scripts/m1823 mit Python 3, NumPy und pandas. Dieser Befehl benötigt nur die veröffentlichten Dateien einschließlich meta.csv und weekly0/1.csv. Je Kontrast vier Spalten für Summe und Anzahl der ersten und zweiten Gruppe. Für Konten sind dies die Gewinne je Einstiegswoche und Eins.

    OPENBLAS_NUM_THREADS=2 python inference.py --check

Die vollständige Simulation benötigt die lokalen historischen Bestände unter ../v44, ../h18/store, ../s18 sowie ../m1822/panel.csv und ../m1822/ledger.csv. Die Roharchive gehören nicht zum Entwurf. Die unabhängige Claude-Referenz aus #2572, Commit 93e6cbfc9338b41afa612f766bc44b2ffb64fd99, separat auf den Python-Pfad legen.

    python context23.py
    python squeeze.py
    python bench.py
    python prepare.py
    g++ -O3 -ffp-contract=off account.cpp -o account
    ./account > accounts.csv
    python study.py
    OPENBLAS_NUM_THREADS=2 python inference.py
    python audit.py
    PYTHONPATH=../m1823_reference python crosscheck.py

Alle 2.188 ungehedgten Basisbuchungen und 45.381 Rohkursrenditen abgeglichen. Die Hedge-Auszahlungen wurden aus den Teil- und Endzeitpunkten separat rekonstruiert und das ursprüngliche gemeinsame Betamodell gegengeprüft. 320 Punktschätzer und Bootstrap-Reproduktion geprüft. Claudes 11 Tests bestanden. Alle 1.465 Signalentscheidungen, 60.508 Hedge-Renditen und 320 Holm-Werte stimmen mit der Referenz überein. Claude hat weder den gesamten Datenimport noch die Kontosimulation unabhängig wiederholt.
