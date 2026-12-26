# M18.29 · Umsatz, Funding, Open Interest und Liquidationen

Zeitpunkt T ist der Vortag des UTC-Einstiegstags D um 00 Uhr. Alle Merkmale enden spätestens bei T. Es werden 15.278 historische Ereignisse aus M18.25 und je fünf Horizonte h verwendet. Leere Felder bleiben unbekannt. Die Zeitstempel im historischen Archiv belegen keine tatsächliche Zustellung vor einer Order.

| h | Umsatz | Funding | OI | Liquidationen |
|---:|---:|---:|---:|---:|
| 1 | 7.381 | 7.320 | 2.255 | 255 |
| 4 | 7.381 | 7.320 | 2.255 | 255 |
| 12 | 7.381 | 7.320 | 2.255 | 255 |
| 24 | 7.381 | 7.307 | 2.858 | 255 |
| 72 | 7.381 | 7.194 | 2.250 | 0 |

Anzahlen unter den 7.381 zulässigen Signalen mit positiver Veränderung der Renditedifferenz ETH minus BTC. Dieselbe Marktliquidation wiederholt sich für mehrere Kontrakte am selben Tag. In coverage.csv steht liq_days für die Zahl verschiedener Einstiegstage mit verfügbaren Meldungen. all umfasst alle 15.278 Ereignisse, candidate die 7.381 Signale, booked die 853 alphabetisch gebuchten Kandidaten bei einfachen Kosten ohne Verzögerung.

- **volume** misst die prozentuale Veränderung des kontraktspezifischen USDT-Umsatzes als Dezimalwert. Quotient aus [T−h,T) und [T−2h,T−h) abzüglich eins. Beide Summen müssen positiv sein. Vorhandene historische Stunden- und Tagesdaten von Binance USD-M aus h18/inputs.csv. Unter allen 15.278 Ereignissen fehlt TOMOUSDT am 12.11.2023.
- **funding** summiert die tatsächlichen Fundingraten in (T−h,T] je Kontrakt ohne Annualisierung. Der letzte Abrechnungstermin bis einschließlich T−h und der Termin T müssen nachgewiesen sein. Die archivierten Folgeintervalle von einer, zwei, vier oder acht Stunden müssen zu den Zeitabständen passen. Bei unklarer Taktänderung bleibt der Wert leer. Positive Raten begünstigten zur jeweiligen Abrechnung den Short. Der 24h-Abgleich gegen alle 15.152 bekannten Werte der Vorstudie stimmt überein. Das spätere Funding der offenen Position ist kein Eingangsmerkmal.
- **oi** ist die Anzahl offener Kontrakte bei T geteilt durch den Wert bei T−h minus eins. Nur exakte Zeitpunkte mit positiven Werten aus s18/audit_oi.csv und für 24h aus oi26/data.csv. Letztere Daten wurden in M18.26 speziell für frühere Kontobuchungen erweitert. Unter den 853 gebuchten Shorts stehen daher für 24h 846 Messpaare und für die übrigen Fenster jeweils 243 zur Verfügung. Die Verfügbarkeit ist selektiv und kann sich zwischen Platzvergaben unterscheiden.
- **liq** summiert das gemeldete Liquidationsnominal in USDT beider Seiten für BTCUSDT und ETHUSDT. Je Symbol mindestens eine gültige Nachricht mit Ereignis- und Empfangszeit im Intervall [T−h,T). Archivierte [Tardis](https://datasets.tardis.dev/)-Stichproben aus m18liq für Binance Futures liegen nur für Monatserste vor. Darum sind lediglich Einstiege am dritten Kalendertag potenziell abgedeckt. Bei 72h ist kein vollständiges Fenster verfügbar. Kein Beleg für einzelne Altcoins, keine Schätzung fehlender Werte, kein Osiris-Ersatz.

Zur lokalen Wiederholung vor dem Sperrdatum aus context29 erst python context.py, dann python coverage.py ausführen. Erforderlich sind die früheren historischen Arbeitsbestände audited25, h18, v44/cache, fund26, s18, oi26 und m18liq einschließlich der komprimierten Liquidationsdateien. Das erzeugte data.csv hat 76.390 eindeutige Schlüssel aus id und h. Vor jedem Zugriff Datum Europe/Vienna prüfen, ab 01.01.2027 ohne Auswertung abbrechen. Keine Daten aus 2027.
