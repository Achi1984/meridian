# M18.29 · Vergleichsrenditen und Marktbreite

Die Eingangsmenge umfasst 15.278 Ereignisse an 1.467 UTC-Tagen vom 01.12.2021 bis 24.11.2026. Stichtag T ist 00 UTC des Vortags D−1. Für 1, 4, 12, 24 und 72 Stunden misst coinret die einfache Rendite des jeweiligen Kontrakts von T−h bis T, prev die Rendite von T−2h bis T. btc und eth beziehen sich auf dasselbe letzte h-Fenster. Alle Angaben sind Dezimalwerte. Verwendet werden ausschließlich archivierte Eröffnungen zum oder vor dem Stichtag. Ein archivierter Zeitstempel allein belegt keine tatsächliche Zustellung vor einer Order.

Der historische, gleichgewichtete Altcoin-Korb folgt [M18.28](../breadth28/coverage.md). Er enthält auch den Zielkontrakt und später endende Reihen. Es gelten die ursprüngliche Ausschlussliste und sieben positive Tagesumsätze von D−8 bis D−2 sowie verfügbare Opens an D−2 und D−1. market mittelt über alle verfügbaren Renditen dieses Korbs im h-Fenster, ohne das spätere Fortbestehen zu verlangen. Die relative Schwäche ergibt sich aus der Abweichung vom Vergleichswert. Für h gleich 24 Stunden ist die Reihenfolge der Abweichungen zum selben Marktwert an einem Tag exakt die Reihenfolge der eigenen Renditen.

Die Breite B(t) ist der Anteil positiver 24-Stunden-Renditen im jeweiligen historischen Korb. Für jede Schrittweite wird ein fester Teilkorb mit verfügbaren Werten für alle drei Breitenmessungen verwendet. breadth ist B(T), prior ist B(T−h), accel ist [B(T) − 2 B(T−h) + B(T−2h)] / h². Geschwindigkeit ist (breadth − prior) / h. Der Nenner des marktweiten Renditevergleichs kann größer sein als der Nenner der Breite. coverage.csv enthält je Tag und Schrittweite die Zahl der Beobachtungen für Rendite (n_market), Breite (n_breadth) und den vollen Korb (supply).

| h | Ø Renditeabdeckung je Ereignistag | Ø Breitenabdeckung je Ereignistag |
|---|---:|---:|
| 1 | 85,25 % | 85,07 % |
| 4 | 85,25 % | 85,10 % |
| 12 | 85,25 % | 85,10 % |
| 24 | 100 % | 100 % |
| 72 | 100 % | 100 % |

Die kurzen Fenster bevorzugen umsatzstarke Kontrakte. Gewichtet nach den 7.381 zulässigen Einzelsignalen beträgt die Abdeckung der marktweiten Rendite bei 1/4/12 Stunden für 2025 jeweils rund 72 %, für 2026 rund 67 %. Die 24- und 72-Stunden-Fenster bleiben vollständig. Für die eigenen Kurse fehlt unter 76.390 Zeilen nur die vorherige Stundenrendite von SHAZUSDT am 12.11.2026, ID 16298. Dieses Rohereignis erfüllt Z > 0 nicht. Kein Ersatz fehlender Kurse. Die Marktbreite, Geschwindigkeit und Beschleunigung stimmen für alle 852 Seitwärtstage und alle fünf Fenster mit M18.28 überein.

Die Stundenarchive werden gegen die gespeicherten SHA-256-Werte geprüft. Ergänzend erfolgt ein Abgleich mit den vorhandenen Eröffnungen aus Minutenarchiven. Bei Abweichungen über relativer Toleranz 1e−8 bleibt die Stunde unberücksichtigt. 1.754 der abgeglichenen Symbol-Stunden im Gesamtarchiv wurden so behandelt. Die Tageswerte stammen aus der ursprünglichen M13.44-Tagesmatrix.

Vor jedem Zugriff Datum Europe/Vienna prüfen, ab 01.01.2027 ohne Auswertung abbrechen. Keine Daten aus 2027. Zur Reproduktion in diesem Ordner python features.py und python check.py mit den ursprünglichen lokalen Archiven h18, v44, audited25 und den Quellen aus breadth28 ausführen. Die fünf ret*.pkl-Matrizen werden ausschließlich als lokale Zwischenergebnisse für die Peergruppen erzeugt. Die durch den Import erzeugte daily.csv gehört nur zur Seitwärts-Teilstichprobe von M18.28. Für M18.29 gilt die Datei data.csv.
