# Meridian · Jahreszwischenstand 28.12.2026 · ECO161–165

**Keine Freigabe und kein Zusatzbudget.** Stand der abgeschlossenen ALGO-Buchungen bis 14:30 Uhr Wien. Dezember ist reine Betriebsdiagnose. Keine neue Strategie, kein Tuning und keine Änderung am Betrieb. Entwicklung endet am 30.11.2026.

## ECO161 · Zeitrechnung

Für 21 geschlossene Trades der vier eigenständigen ALGO-Konten liegen alle 42 Ein- und Ausstiegszeiten vor. Ein GitHub-Lauf kann zwei Ereignisse enthalten. ALGO165.csv enthält die jeweiligen Job-IDs, Modellzeit und Logausgabe in UTC-Millisekunden. Median der Abstände in Minuten und Sekunden, auf ganze Sekunden gerundet.

| Laufzeit | Anzahl | Einstieg | Ausstieg |
|---|---:|---:|---:|
| 60 | 7 | 23:36 | 22:20 |
| 120 | 6 | 26:52 | 27:00 |
| 240 | 5 | 24:44 | 25:10 |
| 480 | 3 | 18:41 | 19:33 |

ALGO 240 verarbeitet vollständige 15-Minuten-Kerzen mit 90 Sekunden Puffer. Der Median aller zehn Abstände beträgt 24:57. Für den Abstand der protokollierten Befehlszeile zur Ergebnisausgabe beträgt er 1,198 Sekunden. Der größte Teil liegt vor dem Programmaufruf. Planung, Wartezeit des Dienstes und Datenverfügbarkeit lassen sich daraus nicht vollständig aufteilen. Kein Nachweis für Signalempfang, Übermittlung an eine Börse oder eine reale Füllung. Der Journalstand ist über die IDs im jeweiligen GitHub-Actions-Protokoll nachprüfbar.

## ECO162 · Vergleich nach Zeitversatz

| ALGO 240 | Paper netto | L2 netto | Befund |
|---|---:|---:|---|
| 1 | +10,40 | offen | 1.005,40 USDT einschließlich Einstiegsgebühr über 1.000 |
| 2 | +19,01 | +22,36 | Budget eingehalten |
| 3 | +27,62 | +32,32 | Budget eingehalten |
| 4 | −10,83 | −4,60 | Budget eingehalten |
| 5 | −11,93 | offen | Tagesarchiv fehlt |
| 2–4 | +35,81 | +50,09 | Vergleich derselben drei Fälle |

Fünf Paperabschlüsse +34,27 USDT, ohne besten Abschluss +6,65. Die drei vergleichbaren Fälle ergeben nach 4,21 USDT Gebühren und 0,10 USDT Funding rechnerisch 14,28 USDT mehr als im Paperjournal. Diese Differenz belegt keinen Vorteil durch Verzögerung. Keine Hochrechnung und keine Nullsetzung fehlender Ergebnisse.

Gleiche Methodik wie ECO120/125. Erstes vollständiges L2-Zeitniveau strikt nach der Logausgabe plus einer Sekunde. Kauf über Briefseite und Verkauf über Geldseite mit sichtbarer Tiefe, sieben Basispunkte je Seite, Funding auf bestätigte Markpreisminute im Intervall nach Einstieg bis einschließlich Ausstieg. ALGO 240 nutzt die zuvor fixierten ganzen Kontrakte. Simulation ohne garantierte Liquidität, Teilausführungen oder tatsächliche Latenzmessung. Die zweite Rechnung rekonstruiert acht gebundene Segmente mit eigenem Code, verwendet dieselben Archivquellen und prüft keinen zweiten Datenanbieter.

Für 60, 120 und 480 Minuten wurden die gebuchten Mengen unverändert zu denselben Ausgabereferenzen bewertet. Die Bruchstücke von Kontrakten sind keine zulässigen Ordergrößen. Deshalb nur Preisdiagnose in extra165.json. Sechs von sieben, fünf von sechs beziehungsweise drei von drei Fälle haben beide Zeitpunkte. Insgesamt sind 18 von 21 Paaren mit Marktdaten abgedeckt. Drei Fälle vom 28.12. bleiben offen. Keine gemeinsame Renditesumme über die überlappenden Modelle.

- [OKX 27.12.](https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261227/ALGO-USDT-SWAP-L2orderbook-400lv-2026-12-27.tar.gz) wurde mit Prüfsumme gesichert und für den letzten 480er Ausstieg ausgewertet.
- [OKX 28.12.](https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261228/ALGO-USDT-SWAP-L2orderbook-400lv-2026-12-28.tar.gz) lieferte HTTP 404 mit NoSuchKey. Das Paket enthält die Antwort. Kein geplanter Abruf.

## ECO163 · Geteilte Reservierungen

Isolierte SQLite-Simulation. Buchungsprüfung, Kontozulassung, Sperre identischer Signale über Konten, Summengrenzen je Instrument und Gruppe sowie Prüfung offener Verluste laufen innerhalb einer Schreibtransaktion. Ein zweiter paralleler Schreiber mit altem Prüfwert scheitert. Ausstiege bleiben bei überschrittenem Risikobudget möglich. Keine Anbindung an einen Bot. Erforderlich bleiben getrennte Verwahrung des aktuellen Prüfwerts, sichere Wiederherstellung, verlässliche Kursherkunft und durchgängige Instrumentzuordnung. Gleiche Richtung, Coin und Zeit identifizieren ein Signal. Zeitlich verschobene wirtschaftliche Ähnlichkeit wird nur durch die Gruppenlimits begrenzt.

## ECO164 · Cubrik-Demo

Neun virtuelle Positionen. Bilanz und offenes Ergebnis stimmen im Auszug überein. −388,86 USD offenes Ergebnis, davon XRP −378,84 USD. XRP hat einen Plattform-Stopp und stellt 52,10 % des Einstiegsnominals unter angenommener Stablecoin-Parität. Die übrigen acht Positionen haben keinen ausgewiesenen Plattform-Stopp. Ausstiegslogik außerhalb der Plattform unbekannt. Kein Eingriff.

## ECO165 · Entscheidung bis 31.12.2026 um 18 Uhr Wien

1. Keine Kapitalausweitung. Die fünf Paperabschlüsse sind kein belastbarer Nachweis. Das vollständige ausführbare Ergebnis bleibt unbekannt. Daten-, KI-, Betriebs- und Steuerkosten sind nicht als Handelsgebühren enthalten.
2. Priorität für den fehlenden L2-Beleg und für eine unabhängige Prüfung der Zeitkette. Keine kürzeren Zeitparameter aus dem Dezember ableiten. Keine nachträgliche Anpassung des ersten Trades.
3. M19.183 bleibt mit 50 geprüften Quelldateien eingefroren. 2027 bleibt gesperrt. Versuchszahl und Mindestdauer im eingefrorenen Plan bleiben offen. Keine Termine aktiviert. Die externe Abnahme durch Claude und Copilot steht aus.

## Reproduktion im privaten ZIP

Python 3.11+ mit Zeitzonendaten. Alle Befehle aus dem entpackten Hauptverzeichnis. Die isolierten Orderbuchsegmente liegen bei. Die optionale erneute Extraktion mit extract.py erfordert beide ursprünglichen Meridian-Archivteile im Ordner books120 und das OKX-Tagesarchiv des 27.12. als zweites Argument nach dem Ausgabeordner. Die unveränderten Hilfsmodule aus älteren Blöcken befinden sich im Paket.

    sha256sum --quiet -c SHA256SUMS
    python -B end165/timeline.py | cmp - ALGO165.csv
    python -B end165/audit.py | cmp - result165.json
    python -B end165/independent165.py | cmp - verify165/result.json
    python -B end165/decision.py | cmp - decision165.json
    python -B end165/extra.py | cmp - extra165.json
    python -B end165/test165.py
    python -B raw105/freeze-183/verify.py raw105/src
    python -B end160/year.py | cmp - year160.json
