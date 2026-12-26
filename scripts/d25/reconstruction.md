# M18.25 · Vorzeitige Enden und Funding

26.12.2026, Europe/Vienna. Daten ausschließlich aus 2021–2026. Nur Diagnostik mit historischen Binance USD-M-Daten. Vor jedem Zugriff Datum prüfen. Ab 01.01.2027 ohne Auswertung abbrechen.

## Was aus den 151 fehlenden Pfaden wurde

Für alle 151 Ereignisse mit vorhandener Beta, die im M18.23-Minutenbestand fehlten, sind Eröffnungen und Minutenpfade bis zum Prüfende oder letzten beobachteten Handel verfügbar. Die 1.290 Fälle ohne Beta sind nicht Bestandteil dieser Teilprüfung.

- 91 erreichen das Ende von 120 Stunden. Diese Fälle wurden sämtlich wegen der Funding-Intervallprüfung verworfen.
- 60 enden früher. Davon liegen 52 höchstens vier Kalendertage vor dem Serienende. Weitere acht betreffen eine Unterbrechung trotz späterer Symbolhistorie. Es handelt sich um NU, TLM, ICP, CVC, CVX, MDT, AERGO und AIA. Die sieben Fälle ohne früheren Fehlertext zeigen alle vorzeitige Enden.
- Alle 60 letzten Minuten wurden in den Tagesarchiven als letzte Kerze mit positivem Volumen und Transaktionszahl verifiziert. Bei acht lagen die gesamten Umsätze dieser Minute unter 100 USDT. Das geplante Nominal kann kleiner sein.
- Der absolute Abstand zwischen der ersten Transaktion der letzten Minute und dem Schluss des Markpreises derselben Minute, geteilt durch den Markpreis, lag im Median bei 27,64 Basispunkten, im Maximum bei 1.904,20 Basispunkten für BSWUSDT. Der Abstand enthält Zeit- und Preisunterschiede. Er ist keine Messung der Slippage.

Die letzte umsatzpositive Minute ist erst rückblickend bestimmbar. Die Verwendung ihrer Eröffnung am Pfadende ist eine Sensitivitätsannahme und darf weder als vorab bekannter Ausstieg noch als belegte Abrechnung ausgewiesen werden. Letzter Trade und Markpreis sind separat angegeben. Automatische Abrechnungskurse, exakte Handelsstopps und mögliche abweichende Abrechnungsgebühren sind nicht durch diese Archive bestätigt. Ein späterer Eintrag unter demselben Symbol belegt keine Kontinuität des Kontrakts.

## Warum der Intervalltest anschlug

92 Intervallfehler einschließlich TROYUSDT aus der vorzeitig endenden Gruppe. Die monatlichen Funding-Archive stimmen in Zeitstempel auf Minutenbasis, Intervall und Rate vollständig mit der lokalen Quelle in den betroffenen Monaten überein. Bei 30 wechselte das ausgewiesene Intervall gegenüber der vorangehenden Buchung. Bei den übrigen 62 liegt eine gemeinsame Lücke zwischen 00 und 08 UTC am 24.06.2026 bei ausgewiesenen vier Stunden. Ob um 04 UTC keine Abrechnung erfolgte oder eine Meldung fehlt, bleibt offen. Verwendet wurden nur die vorhandenen Buchungen mit Markpreis zum jeweiligen Termin nach dem Einstieg bis einschließlich Pfadende. Eine fehlende Meldung wurde nicht durch einen erfundenen Fundingwert ergänzt.

## Reproduktion

Vor Sperrdatum aus diesem Ordner mit Python, pandas, NumPy und curl über python reconstruct.py. Erwartet benachbarten v44-Bestand einschließlich cache, patch, beta.csv, f.err und events18.csv. Öffentliche Daten von https://data.binance.vision/data/futures/um/ mit daily/klines, daily/markPriceKlines jeweils 1m und monthly/fundingRate. Roharchive und lokale Binärpfade sind nicht im Entwurf.

reconstructed.csv enthält den ursprünglichen Fehlerstatus flag, den kalenderbasierten Indikator near, Minuten seit 00 UTC bis einschließlich end, letzte beobachtete Kurse und Umsatz in USDT bei Abbruch, kumuliertes Funding relativ zum Einstieg, Angaben zur Intervallverletzung und Kostenrate je Seite. funding_audit.csv enthält je Verletzung die benachbarten Raten und die Anzahl abgeglichener Einträge im Archivmonat. final_paths.npz führt die Signal-ID id, normalisierte OHLC-Pfade a, kumuliertes Funding f, Kostenrate fee und letzten gültigen Index end. Jenseits des Endpunkts bleiben Felder leer.
