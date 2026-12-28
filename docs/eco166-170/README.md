# Meridian · ECO166–170 · Entscheidungsstand 28.12.2026

**Empfehlung bis 31.12.2026 um 18 Uhr Wien** · Kein neues Kapital, keine Aktivierung und keine zusätzlichen Dienste. ALGO 240 bleibt ein Beobachtungskandidat. Dezember dient ausschließlich der Betriebsdiagnose. Keine neue Strategie, kein Tuning und keine Änderung einer bestehenden Buchung. Entwicklungsstichtag 30.11.2026.

## ECO166 · Archivabdeckung

Der [erneute OKX-Abruf](https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261228/ALGO-USDT-SWAP-L2orderbook-400lv-2026-12-28.tar.gz) ergab HTTP 404 mit NoSuchKey. Der Auszug liegt in raw170/missing.xml. Betroffen sind die jeweils letzten Abschlüsse der Laufzeiten 60, 120 und 240. Keine Ersatzkurse und keine automatische Wiederholung. Für 18 von 21 bereits abgeschlossenen Paaren lagen beide L2-Segmente vor.

## ECO167 · Einzelabrechnung in USDT

Die feste Regel steht in protocol.md. Zwei unabhängige Implementierungen haben dieselben Rohsegmente und protokollierten Zeiten ausgewertet. Für jeden Fall wurden Kontraktzahl, Modellzeitpunkte, Gebühren, Funding und Nettoergebnis abgeglichen. Der Einsatz ist je Trade begrenzt. Es wird kein einzelnes lückenlos finanzierbares Konto simuliert.

| Minuten | Paare | Paper | L2 netto | L2 ohne besten Fall |
|---|---:|---:|---:|---:|
| 60 | 5/7 | −29,07 | +25,78 | +6,96 |
| 120 | 5/6 | +11,80 | +62,42 | +17,69 |
| 240 | 4/5 | +46,21 | +73,60 | +41,27 |
| 480 | 3/3 | +33,90 | +52,85 | −1,60 |

ALGO 240 Nr. 1 ergibt mit einheitlicher Bemessung 1.000 Kontrakte und 999,41 USDT einschließlich Gebühr. In ECO165 waren 1.006 Kontrakte vorgegeben und das Limit überschritten. Der frühere Befund bleibt für diese Menge gültig. Der Unterschied zu den Paperwerten umfasst Kurs- und Mengeneffekte. Der fünfte Fall mit −11,93 USDT im Journal fehlt in der Teilrechnung. Das vollständige Paperergebnis ist +34,27 USDT.

ALGO 60 Nr. 4 überschreitet mit 1.000,25208668 das Limit und fehlt einschließlich seines positiven Paperbeitrags von 26,22 im Vergleich. Nr. 4 und 5 teilen sich Ausstiegs- und Einstiegszeitpunkt. Die Reihenfolge und Kapitalfreigabe sind nicht belegt. Keine Addition der vier Reihen. Gemeinsame Signale, kurze Historie, unterschiedliche Abdeckung und unverifizierte Ausführungen verhindern eine belastbare Rangfolge. Steuern, Arbeitszeit und laufende Infrastrukturkosten sind nicht enthalten.

## ECO168 · Technischer Entwurf ohne Aktivierung

Ein später freizugebender Beobachter würde den vom Datenanbieter bestätigten Kerzenschluss, den Zeitpunkt der Verfügbarkeit, den lokalen Empfang, die Entscheidung und die dauerhafte Protokollierung getrennt in UTC-Millisekunden erfassen. Identität aus Instrument, Quelle, Versionsstand und Kerzenende. Zusätzlich Rohdatenprüfsumme, Synchronisationsstatus, Empfangssequenz und monoton gemessene Prozessdauer aufbewahren. Originalereignisse unveränderlich schreiben. Bei einer Abweichung die Revision getrennt sichern und den betroffenen Fall sperren. Keine nachträgliche Rekonstruktion des Empfangs aus dem Log.

timing.py prüft die ersten fünf Zeiten und erkennt Wiederholungen und Revisionen an künstlichen Daten. Der Offline-Test setzt eine strengere Datumsgrenze zum 30.11.2026. Keine Verbindung zu Datendiensten oder Bots. Der aktuelle Ansatz braucht eine vollständig abgeschlossene Viertelstunde plus Puffer. Ein früherer Ausstieg zum historischen Kerzenbeginn ist dadurch nicht nachgewiesen. Eine Änderung der Handelslogik würde eine eigene Entscheidung erfordern.

## ECO169 · Unabhängige Risikoprüfung

Zehn Basistests dokumentieren auch Fehler der alten Fassung. Der separate Entwurf safe.py prüft Kurse gegen die letzte Teilfüllung, setzt den Tagesverbrauch beim ersten Antrag nach Wiener Mitternacht korrekt zurück und gleicht Journal und Prüfwert mit einem zweiten SQLite-Datenbestand ab. Offene Reservierungen bleiben bestehen. Die 14 unabhängigen Nachtests umfassen auch einen absichtlich reproduzierten Restfehler. Werden alle drei Stände gemeinsam zurückgesetzt, kann die lokale Prüfung das nicht erkennen. Vor einem Einsatz ist ein unabhängig verwahrter aktueller Nachweis nötig. Die lokale Simulation schützt kein produktives Konto.

## ECO170 · Freigabematrix

| Entscheidung | Stand und Empfehlung | Noch erforderlich |
|---|---|---|
| ALGO-Ausführung | Offen, keine Kapitalzuteilung | Zuständige Datenprüfung ergänzt 28.12. mit identischer Regel, Empfang und Füllung gesondert nachweisen |
| Signalzeit | Entwurf behalten | Unabhängige Prüfung der Zeitquelle, Vollständigkeit und Revisionen vor einer getrennten Freigabe |
| Gemeinsames Budget | Offline belassen | Getrennte Verwahrung und Wiederherstellung einschließlich gemeinsamem Rücksetzen prüfen |
| Wirtschaftlichkeit | Kein Ausbau | Vollkosten, risikogleicher Vergleich und bisherige statistische Hürden bleiben offen |
| M19.183 | Eingefroren und gesperrt | 50 Quelldateien geprüft. Versuchszahl und Mindestdauer ungeklärt. Keine Erfassung oder Entwicklung mit 2027 |
| Externe Abnahme | Offen | Claude und Copilot prüfen getrennt. Nur Christoph entscheidet über Freigaben |

## Wiederholung im privaten Paket

Python 3.11+ mit Zeitzonendaten. Die Vergleichsrechnung läuft offline. Im Originalarchiv fehlende Fälle wurden zum Prüfstand festgehalten. Für eine spätere Archivprüfung ist eine separate, versionierte Eingabe erforderlich.

    sha256sum --quiet -c SHA256SUMS
    python -B end165/timeline.py | cmp - ALGO165.csv
    python -B end170/accounting.py | cmp - rows170.json
    python -B end170/independent170.py | cmp - verify170/result.json
    python -B end170/compare.py | cmp - summary170.json
    python -B end170/compare.py --csv | cmp - ALGO170.csv
    python -B end170/review.py
    python -B end170/test170.py
    python -B end170/retest.py
    python -B raw105/freeze-183/verify.py raw105/src
    python -B end160/year.py | cmp - year160.json
