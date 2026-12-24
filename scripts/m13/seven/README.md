# M13.36–40 · Tag 7 nach dem Listing

**Keine Paperfreigabe.** Alle acht Kontoregeln scheitern an der vorab festgelegten statistischen Prüfung. Der historische Gewinn der Basis blieb nach dem Kosten- und Wochenstress positiv. Der Squeeze-Ausstieg senkte den maximalen Rückgang und die Zahl der Verluste über Plan, kostete aber 72,95 USDT netto.

## Vergleich ab 1.000 USDT

| Regel | Trades | Netto USDT | Max. Rückgang | Netto bei doppelten Kosten ohne die fünf besten Wochen | Verluste über Plan |
|---|---:|---:|---:|---:|---:|
| 10 % Stopp | 138 | 250,76 | 5,50 % | 52,85 | 36 |
| Squeeze | 141 | 177,81 | 4,77 % | 33,89 | 19 |
| Umsatz | 131 | 246,39 | 5,50 % | 54,30 | 36 |
| Open Interest | 76 | 106,23 | 5,88 % | −10,50 | 22 |
| Funding | 115 | 212,08 | 6,47 % | 48,41 | 26 |
| Alle drei Filter | 62 | 71,38 | 5,79 % | −34,90 | 15 |
| 5 % Stopp | 140 | 203,00 | 6,55 % | −71,87 | 47 |
| 15 % Stopp | 135 | 172,91 | 5,66 % | 24,89 | 25 |

Kumulierte Ergebnisse vom 01.12.2021 bis 30.11.2026 UTC. Die Basis hatte 68 positive Abschlüsse. 34 weitere Signale entfielen wegen des Tageslimits und 13 wegen belegter Plätze. Gebührenmodell 15,32 USDT, Fundingbeitrag −23,43 USDT, beides im Netto. Vor 2024 +63,99 und ab 2024 +186,77 USDT im selben Lauf. Der schlimmste Verlust bei FHEUSDT am 19.04.2025 betrug 12,80 USDT bei 6,08 USDT geplantem Risiko. Stopps garantieren den Planwert im Modell nicht.

## Warum der Schutz Gewinn kostet

Von 80 Squeeze-Ausstiegen betrafen 78 auch im Basiskonto eröffnete Positionen. Mit jeweils identischer Basisgröße brachten 45 frühere Ausstiege 253,00 USDT und 33 kosteten 318,36 USDT. Die drei zusätzlich möglichen Positionen verloren 3,90 USDT. Andere Positionsgrößen erklären die verbleibende Differenz von rund −3,69 USDT. Diese Zerlegung ist deskriptiv.

## Regeln und Grenzen

Vorabplan #2366 auf #2365. Für 185 auswertbare Ereignisse aus #2329 lagen jeweils 7.200 Minuten vor. Vier weitere der ursprünglich 189 Fälle blieben wie im Ausgangstest ohne vollständige Daten ausgeschlossen. Tag 7 bezieht sich auf den ersten beobachteten Handelstag des Binance-USD-M-Kontrakts. BTC zwischen −5 und +5 Prozent über D−31 bis D−1. Einstieg zum Tagesopen, maximal fünf Tage. Ein neuer Short pro UTC-Tag alphabetisch, drei gleichzeitig, 2× Marginmodell, je höchstens 100 USDT nominal. 0,5 Prozent des Kontos inkl. modellierter Kosten als Planrisiko, Halbierung ab 5 Prozent Rückgang und Viertelung ab 10 Prozent. Tagesstopp 3 Prozent, dauerhafte Sperre bei 15 Prozent Rückgang, Wartungsmarge 5 Prozent. Keine Liquidation im Modell. Keine 30-Tage-Korrelation für junge Kontrakte. Tageslimit als vereinfachte Ersatzregel.

10 bzw. 20 Basispunkte je Seite inklusive angenommener Ausführungskosten. Funding nach Einstieg bis einschließlich Ausstieg. Stopp bei Berührung zum höchsten Wert aus Schwelle, Minutenopen und Folgeopen. Squeeze nach 60 Minuten mit mindestens 5 Prozent Anstieg und mindestens verdoppeltem Umsatz der letzten 15 Minuten gegenüber den 15 davor bei positiver Vergleichsbasis. Folgeopen, Stopp hat Vorrang. Umsatzfilter ab 10 Mio. USDT Tagesmittel D−6 bis D−2. OI-Filter mit Änderung höchstens null am Vortag von 00:00 bis 23:45 UTC als Näherung für 24 Stunden. Letztes Funding vor Einstieg mindestens null. Fehlende Filterdaten sperren betroffene Einstiege.

Bewertung zum Minutenopen mit Ausstiegskostenreserve. Keine echten Fills, keine Orderbuchwarteschlange oder börsenspezifische Markpreis-Liquidation. Intraminutenrisiken können unterschätzt sein. Daten, Kontrakte und Kosten entsprechen keiner verifizierten OKX-Ausführung. Entfernung der fünf besten Einstiegswochen nachträglich bei unveränderten Größen. Keine unabhängige Testperiode.

## Statistik und Reproduktion

262 Wochen einschließlich Nullwochen, 20.000 zentrierte zirkuläre Vierwochen-Blockziehungen, Seed 1332. Holm über 85 frühere und acht neue Reihen in family.csv. Zusätzlich konservative Bonferroni-Prüfung mit 93 Vergleichen. Die Basis erreicht t 2,289 und Holm 0,658. Die frühere Einzelereignisreihe bleibt mit Holm 0,04185 auffällig. Sie beschreibt kein kapitalbegrenztes Konto. Das vorab geforderte t über 3 erreicht keine neue Reihe. Kein Handel, kein neuer Testbetrieb. 2027 ist reserviert.

Im Verzeichnis seven mit Python 3.10+, NumPy und pandas. Eingaben aus registry/README.md im übergeordneten Verzeichnis. Minutenarchive aus GitHub Actions 51539060790, Prüfsummen in raw.sha256. Nach Ablauf der Aufbewahrung kann collect2366.py mit jobs.csv für Partitionsnummern 0 bis 7 neu sammeln. Bei neuen gzip-Zeitstempeln erst die entpackten Inhalte gegen content.sha256 prüfen und nur bei Übereinstimmung die lokalen raw.sha256 neu erzeugen. Keine laufenden Systeme erforderlich.

    python -m unittest
    python -m unittest discover -s skeptic
    python study.py
    python check40.py
    python attribution.py
    cat fills.part* | cmp - fills.csv

Claude #2367 prüft den ersten Alarm für alle 185 Pfade mit eigenem Code. Die unabhängige Codex-Gegenrechnung kontrolliert 1.876 Ausstiege, Gebühren, Funding und Netto bei gegebenen Größen. Sie prüft keine eigenständige Auswahl der Kontobelegung. Die 16 Kontoläufe und ihre Ergebnisse stehen in results.csv. Die Freigabespalte steht jeweils beim Standardkostensatz und bezieht den Stresslauf ein.
