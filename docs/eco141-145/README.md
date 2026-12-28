# Meridian · ECO141–145 · IN07–09 · 28.12.2026

**Keine Freigabe.** Betriebsdiagnose aus den vorhandenen Dezemberjournalen. Stichtag für Entwicklung bleibt 30.11.2026. Keine neue Strategie, kein Zeitplan, keine Botanbindung. M19.183 und 2027 bleiben gesperrt. Externe Abnahmen ausständig.

## ECO141 und ECO142 · Einzelbeleg

GitHub v12-algo-240/state.json, Blob bf15e6e6f4162e1eda301eac1c2019c791f2774d um 12:00 Wien laut Journal. Gegenüber b9cf035d3fbfcf36a8d2b63b8062ebbe08100a03 zwei Folgecommits mit Änderung nur an state.json. delta.json ist die daraus abgeleitete leere Ereignisliste. Vier abgeschlossene Trades +46,21 USDT, mit Bewertung +48,16 USDT. Position seit 10:15 offen. Modell 14:15, vollständige Kerze mit Puffer frühestens 14:31:30. Nach Eingang den ersten neuen Abschluss mit end140/receipt.py gegen raw140/algo.json prüfen. Bei fehlendem Beleg bleibt Netto unbekannt.

Einstiegslog 10:32:46,180 Wien, keine Messung des Signalempfangs. Im vorliegenden OKX-Auszug erster Kauf danach bei 0,10493, im gleichen Millisekundenfenster 30 kaufseitige Kontrakte. Budget 1.000 USDT, 10 ALGO je Kontrakt, 7 Basispunkte Einstiegsgebühr. Ganze Kontrakte durch Abrunden von Budget geteilt durch gebührenbelasteten Kontraktwert. 957 zum Modellkurs 0,10435 und 952 zum beobachteten Kurs. Modellmenge 958,3134. Weder der Einzelumsatz noch die Budgetgrenze belegen eine Füllung. Für die spätere Prüfung fehlen dokumentierter Empfang, aktuelle Instrumentbedingungen, zeitgleiche Tiefe beider Seiten, Fundingabgleich und Ausstiegsbeleg.

## ECO143 und ECO144 · Gemeinsame Grenzen

budget.py ist ein isoliertes SQLite-Testmodell. Neue leere Datenbank verwenden. Alle Beträge ganzzahlig in einer gemeinsamen kleinsten Einheit. Pro Los geschätztes Verlustrisiko plus Gebühren für beide Seiten bis zur Füllung, danach nur noch die Restgebühr und offenes Verlustrisiko. Tatsächliche Gebühren, negative Bruttoausstiege und positives Funding als Aufwand belasten den Wiener Buchungstag. Gewinne und Gutschriften schaffen kein zusätzliches Budget. Neue Reservierungen scheitern bei Überziehung. Ausstiege und Bestätigungen bleiben verarbeitbar. Offene Reservierungen überdauern Mitternacht.

Monotone Millisekunden, stabile Nachrichten-ID, eigene ID pro Ausstiegszyklus. Verspätete Buchungen erfordern manuellen Abgleich. Keine Überwachung von Marktwert, Liquidation, Datenmanipulation, dynamischer Korrelation oder externer Orders. Gleicher Coin, Zeitpunkt und Richtung blockieren eine zweite Reservierung. Das statische Gruppenlimit summiert gegenläufige Positionen ohne Ausgleich. Testzahlen sind keine empfohlenen Kontolimits.

## ECO145 · Entscheidung

21 getrennte V12-Konten im fixierten ECO135-Stand, 74 Abschlüsse vom 22. bis zum unvollständigen 28.12. Netto −641,97 USDT mit 89,23 Modellkosten und −1,72 signiertem Funding bereits enthalten. Schlechtester Tag am 23.12. mit 25 Abschlüssen, −432,68 netto und −610,82 aus negativen Nettoabschlüssen. Anders als bei der laufenden Testreserve werden alle Kosten hier dem Abschlusstag zugeordnet. Die Verlustsumme darf daher nicht als Verbrauch der Testreserve interpretiert werden.

Eigener Abgleich der Tagessummen, negativen Abschlüsse und gleichzeitigen Coin-Nominale mit der unabhängigen Rekonstruktion aus den Journalen. ALGO erreicht 6.000 USDT über sechs Konten. Getrennte Konten mit überlappenden Signalen ergeben keine Portfoliorendite. Kein Rückschluss auf andere Bots, laufende Vollkosten oder Steuerwirkung. Ausweitung zurückstellen.

## IN07–09 · Quellenprüfung

- IN07. [TreasuryDirect](https://www.treasurydirect.gov/auctions/announcements-data-results/announcement-results-press-releases/auction-results/) aktualisiert die Ergebnisse laufend. Für die beiden vorliegenden Dokumente fehlt der historische Erstempfang. Keine Rekonstruktion aus PDF-Erstellung.
- IN08. Die [NYSE-TAQ-Stichprobe](https://ftp.nyse.com/Historical%20Data%20Samples/DAILY%20TAQ/) führt NBBO für 1. und 2. Juli, keine passenden Dateien für 7. Oktober oder 10. November 2026. [Alpaca](https://docs.alpaca.markets/us/docs/market-data-faq) beschreibt historische SIP-Abfragen mit zeitlichem Abstand. Der anonyme Abruf ergab 401. Vorhandenes Zugriffsrecht und tatsächliche IEF-Abdeckung sind ungeklärt. Keine Registrierung und kein Kauf.
- IN09. quotes.py prüft synthetische, bereits normalisierte IEF-SIP-Daten, Zeitfolge, positive Größen und Geld-/Briefrelation. Rechte und Vollständigkeit sind Eingabeerklärungen, keine eigenständigen Nachweise. Gleiche Millisekunden erfordern feinere Auflösung und werden abgelehnt. Kein Renditetest.

## Offline erneut prüfen

Privates Paket entpacken. Python 3.11+ mit Zeitzonendaten. Auf GitHub steht nur der Code und diese Methodik. Dort liegt end140 im Vorgängerverzeichnis docs/eco136-140. Für die Reproduktion gilt die Paketstruktur.

    sha256sum --quiet -c SHA256SUMS
    python -B end140/test140.py
    python -B end145/test145.py
    python -B end145/independent.py | cmp - verify145/result.json
    python -B end145/report.py | cmp - report145.json
