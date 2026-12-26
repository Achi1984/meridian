# M18.26 · Historisches Marktumfeld

Am Einstiegstag D wurde das Binance-USD-M-Universum aus dem archivierten M13.44-Bestand bis D−1 um 00 UTC rekonstruiert. Alle 15.278 Ereignisränge stimmen mit den gespeicherten Werten überein. Das Marktumfeld umfasst alle USDT-Altcoin-Kontrakte der ursprünglichen Umsatzrangliste vor der Rangbeschränkung. BTC und ETH sind gemäß ursprünglicher Ausschlussliste ausgenommen. Voraussetzung sind sieben positive Tagesumsätze von D−8 bis D−2 und beide täglichen Eröffnungen an D−2 und D−1. Keine Selektion nach späterem Fortbestand.

- supply zählt beobachtete Kontrakte als Maß für die Marktgröße. Dies ist weder die Token-Umlaufmenge noch die Zahl bestätigter handelbarer Instrumente.
- breadth zählt den Anteil positiver einfacher 24-Stunden-Renditen bis D−1.
- rotation misst die gleichgewichtete Altcoin-Rendite abzüglich der BTC-Rendite im selben Fenster. Relative Preisentwicklung ist kein direkter Kapitalfluss.
- dispersion ist die Populationsstandardabweichung der Einzelrenditen.

| Basis, jeder Tag einmal | Tage | Kontrakte min–max | Ø Kontrakte | Ø Breite | Ø Rotation | Ø Streuung |
|---|---:|---:|---:|---:|---:|---:|
| Alle Ereignisse früh | 527 | 85–232 | 153,57 | 46,26 % | −0,31 % | 3,58 % |
| Alle Ereignisse spät | 940 | 233–537 | 416,37 | 44,89 % | −0,27 % | 5,56 % |
| Gebuchte Kandidatentage früh | 180 | 86–232 | 153,89 | 50,40 % | +0,09 % | 3,70 % |
| Gebuchte Kandidatentage spät | 337 | 233–537 | 421,25 | 54,76 % | +0,43 % | 5,74 % |

Früh und spät bezeichnen 2021–23 und 2024–26. Die Kandidatentage beziehen sich auf das alphabetische Konto mit einfachen Kosten und ohne Verzögerung. Für die beobachtete Kontraktzahl gibt es zwischen den Zeiträumen keine Überschneidung. Der isolierte Beitrag des gewachsenen Angebots zum Periodenunterschied ist ohne zusätzliche Annahmen nicht identifizierbar. Der Rang 151–200 hatte früh an vielen Tagen weniger mögliche Kandidaten.

159 einbezogene Symbolreihen haben am Archivende keinen Open. In 162 Symbol-Tagesfällen lag trotz Umsatzrang keine vollständige Rendite vor. Eine statische Ausschlussliste, späte erste Tagesgeschäfte und nicht bestätigte historische Datenlieferung begrenzen die Aussage. Die umsatzbasierten Ränge bleiben unverändert.

Vor jedem Zugriff das Datum in Europe/Vienna prüfen, ab 01.01.2027 ohne Auswertung stoppen. Vor diesem Datum erzeugt python market.py im Ordner market26 aus lokalen v44- und M18.25-Eingaben data.csv je ID sowie days.csv je Ereignistag. Anteile und Renditen stehen in Dezimalform.
