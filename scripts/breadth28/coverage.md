# M18.28 · Marktbreite vor Einstieg

Zeitgrenze T ist der Vortag des Einstiegstags D um 00 UTC. Der ursprüngliche historische Umsatzkorb aus M18.26 umfasst für D alle Altcoin-USDT-Kontrakte der Ausschlusslogik aus select30.py mit sieben positiven Tagesumsätzen D−8 bis D−2 und beiden Opens D−2 und D−1. BTC und ETH werden separat behandelt. Später eingestellte Reihen bleiben erhalten. Alle wieder berechneten Tageswerte für Größe, Breite, Rotation und Streuung stimmen an den 852 untersuchten D mit M18.26 überein.

Die Breite B(t) ist der Anteil der Kontrakte mit positiver einfacher Rendite von t−24h bis t, berechnet aus UTC-Opens. Für jede Schrittweite h in Stunden wird derselbe Bestand über alle drei Messpunkte verwendet. Er ist der am Stichtag T ermittelte historische Korb, eingeschränkt auf verfügbare Kurse an allen benötigten Endpunkten. Die historische Dynamik wird rückblickend am Informationsstand T berechnet. Frühere Korbmitglieder werden nicht durch heutige Überlebende ersetzt.

- speedH = [B(T) − B(T−h)] / h, Dezimalanteile pro Stunde.
- accelH = [B(T) − 2 B(T−h) + B(T−2h)] / h², Dezimalanteile pro Quadratstunde.
- nH ist die Anzahl der Kontrakte mit vollständigen Messungen, bH deren Breite an T. supply und breadth stehen für den gesamten historischen Korb.
- altret misst die gleichgewichtete Rendite des Korbs während der letzten 24h bis T, rotation deren Differenz zu BTC. Diese Preisrelation beobachtet keine Nettozuflüsse. dispersion ist die Querschnitts-Standardabweichung.
- volume ist die relative Änderung des gesamten USDT-Handelsumsatzes des festen Altcoin-Korbs von D−3 auf D−2. vol_usdt ist der absolute Umsatz am D−2. btcshare ist der BTC-Umsatzanteil am D−2 innerhalb von BTC, ETH und diesem Korb auf Binance USD-M. Dieser Wert misst keine Marktkapitalisierungsdominanz.

| Schrittweite | Symboltage von 287.536 | Tage mit vollem Korb von 852 |
|---|---:|---:|
| 1h | 224.103 | 241 |
| 4h | 224.222 | 241 |
| 12h | 224.263 | 241 |
| 24h | 287.536 | 852 |
| 72h | 287.536 | 852 |

Die Stundenarchive h18 wurden ursprünglich für liquide Kontrakte erhoben. Von 17.655 benötigten Symbolmonaten sind 14.235 in diesem Archiv mit Prüfsumme enthalten. Aus dem vorhandenen M13.44-Minutenbestand wurden exakte Stundenanfänge ergänzt, bei Widerspruch bleibt die Beobachtung leer. Die Abdeckung bei 1/4/12 Stunden ist zugunsten umsatzstärkerer Kontrakte verzerrt. Sie beträgt im Mittel je ursprünglicher Kandidatenbuchung früh 97,0 %, 2025 71,7 % und 2026 68,8–68,9 %. Bei 24 und 72 Stunden ist die Messung vollständig. Zeitstempel im Archiv belegen keine tatsächliche Zustellung vor einer Order.

Zur Reproduktion mit lokalen historischen Arbeitsbeständen v44, audited25, h18 und market26 aus diesem Verzeichnis python source.py, danach python hourly.py und python check.py. Vor jedem Zugriff Datum in Europe/Vienna prüfen. Ab 01.01.2027 ohne Auswertung abbrechen.
