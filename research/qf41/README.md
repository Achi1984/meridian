# QF41–49 · Zwischenverluste von ALGO 120/240 und WLD

[Vorabregeln #3308](https://github.com/Achi1984/meridian/issues/3308#issuecomment-8248123676) · [Korrektur der WLD-Menge vor der Portfoliorechnung](https://github.com/Achi1984/meridian/issues/3308#issuecomment-8248179981) · [QF50 iOS](https://github.com/Achi1984/meridian/pull/3314)

## QF41–45 · Eingefrorene Positionen

39 abgeschlossene Modelltrades aus [QF31](https://github.com/Achi1984/meridian/tree/8b47de58b1bb86f3470cf303766b914789cd97a6/research/qf31). Keine Änderung der Größen oder Neubelegung bei früherem Ausstieg. Eine offene WLD-Position außerhalb des Fensters bleibt ausgeschlossen. Keine bestätigten Fills. Ausführungsverzögerungen siehe ../ts61. Alle Werte in USDT.

| Modell | Netto | Rückgang nur Abschlüsse | Rückgang auf Minutenbasis | Größter offener Kursverlust |
|---|---:|---:|---:|---:|
| Original | 116,62 | 43,39 | 73,17 | 33,95 |
| EWMA | 112,19 | 32,99 | 61,03 | 35,96 |
| Limit 1.000 | 63,09 | 23,56 | 38,45 | 14,39 |
| Limit und EWMA | 61,70 | 18,78 | 33,57 | 16,90 |

Bei gleichem Limit verringerte EWMA den stärksten Rückgang vom bisherigen Höchststand um 4,88. Der größte offene Verlust stieg um 2,51. Die Stichprobe erlaubt keine Auswahl. Alle vier größten Rückgänge traten am 29.12.2026 um 17:13 UTC auf. In 79 Minuten lagen WLD und mindestens ein ALGO-Arm gleichzeitig im Minus. Gleicher ALGO-Kurs für beide Arme. Gewinne anderer offener Positionen gehen in die Summe ein. Die einzelnen ungünstigsten Kursausschläge werden nie addiert.

* bars.csv enthält 10.515 bestätigte Instrumentminuten (OKX ALGO-USDT-SWAP und WLD-USDT-SWAP, Unix-ms UTC, Handelskurse). Elf Kerzen ohne Umsatz bleiben als Kursbeobachtungen enthalten. exits.csv ergänzt acht ALGO-Eröffnungskurse ausschließlich zur Prüfung. Alle 17 ALGO-Ausstiegspreise stimmen mit dem jeweiligen Minuten-Open überein.
* WLD-Netto lässt sich mit Menge 100 / Entry-Fill für alle 22 Trades reproduzieren. Die vorab angenommene Menge 100 / Entry-Mid erzeugt Abweichungen bis 0,003. Die Kontrollrechnung mid_control behält das gebuchte Endergebnis bei. Zwei Zeitausstiege am Open. Bei 20 Stops/Zielen wird die erste Minute mit Berührung des aus dem Fill vor 5 bp Slippage abgeleiteten Kurses verwendet. Innerhalb dieser Minute ist die Reihenfolge unbekannt. Für die Einzelposition zählen dort nur Open und Berührung. Einzelwerte adverse sind beobachtete bzw. rekonstruierte Verlustbeträge, keine garantierten Obergrenzen.
* Jede volle Minute ab Einstieg wird zum Schlusskurs bewertet. Am Austrittszeitpunkt ersetzt der Nettowert die offene Bewertung. Bei Berührung wird der Abschluss am Ende der Berührungsminute verbucht. Die Einstandspreise enthalten modellierte Slippage. Gebühren und Funding gehen erst beim Abschluss ein. Drawdown ab null auf kumuliertem Netto plus offenen Preisänderungen. Intraminutenverluste und tatsächliche Mark-Price-Pfade bleiben unbekannt.

## QF46–49 · Fester Stressvergleich

Pro Modell 1.000 USDT angenommene Sicherheiten ohne aufgelaufenen PnL. Simultane Gegenbewegung je Position ohne Diversifikationsbonus, 50 bp Schließkosten als pauschaler Liquiditätsstress. 1 % Erhaltung auf das höchste Bruttonominal der ursprünglichen Reservierungsintervalle. Kein empirisches Orderbuchmodell.

| Modell | Nominalspitze | Verlust 5 % | Verlust 10 % | Restpuffer bei 10 % |
|---|---:|---:|---:|---:|
| Original | 2.100,00 | 115,50 | 220,50 | 758,50 |
| EWMA | 2.032,31 | 111,78 | 213,39 | 766,28 |
| Limit | 1.000,00 | 55,00 | 105,00 | 885,00 |
| Limit und EWMA | 1.000,00 | 55,00 | 105,00 | 885,00 |

zero_buffer_shock = 1.000 / Nominalspitze − 0,015. Rein rechnerischer Abstand zur Erschöpfung des Modellpuffers. Tatsächlicher Liquidationspreis unbekannt, da historische Markpreise, Marginkonten, Staffelgrenzen und Sicherheiten nicht belegt sind.

## Reproduktion

Python 3.11+ im Ordner research/qf41. Offline und ohne Aktivierung.

    python -B -m unittest
    python -B replay.py > /tmp/qf41.json
    cmp results.json /tmp/qf41.json

Optional mit curl und öffentlicher OKX-API über collect.py und exits.py in neue Dateien. Datenquellen und SHA-256 im Code. Der erste HTTP-Abruf über urllib scheiterte mit 403, curl lieferte alle Kerzen.

    python -B collect.py /tmp/bars41.csv
    python -B exits.py /tmp/exits41.csv

Gegenprüfung #3311 auf 1b6f93086ec9e668ccec7fca5e3182cee9f7695d mit denselben Ausstiegsminuten, Mengen und Preisen reproduziert alle acht Portfoliokennzahlen zu Rückgang und offenem Verlust. Claude #3310, Lauf 52926898360, unabhängig berechnete Spitzen und Puffer stimmen auf vier Dezimalstellen. Beides sind Rechenprüfungen, keine unabhängigen Handelszeiträume.
