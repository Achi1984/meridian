# TTF300 | Protokoll für eine künftige Beobachtung

Status vorbereitet und inaktiv. Keine Orders, keine Konten, keine laufenden Aufträge. Der historische Vergleich umfasst 2022–2026. Nur neue und vor der Auswertung protokollierte Entscheidungen zählen für die spätere Beobachtung. Rückwirkend rekonstruierte Signale bleiben Entwicklung.

## Festgelegter Ablauf

1. Ab dem ersten vollständigen UTC-Montag nach einer späteren Freigabe den unveränderten TTF135-Pfad als primäre Beobachtung führen. TTF290 und TTF295 nur getrennt als diagnostische Vergleiche. Keine Kombination, keine parameterabhängige Auswahl. Startwert je 1000 USDT ohne Hebel, Rest unverzinst.
2. Nach jedem UTC-Tagesschluss die tatsächlich vorliegenden Bars, ihre Empfangszeit, den BTC-Wochenwert, die Programmversion und die Ausgabe vor der Folgebewertung unveränderlich ablegen. Bei Lücken oder ungesicherter Herkunft Beobachtung als unvollständig markieren. Keine Ersatzwerte. Den frühesten nach Signalerstellung beobachteten handelbaren Kurs mit Zeitstempel und verfügbarer Menge getrennt vom idealisierten Open dokumentieren. Fehlt der Nachweis, keine Aussage über reale Ausführbarkeit.
3. Pro Woche gelten die Zielquoten am Montag. Beim ersten datierten Kürzungssignal wird die dann gehaltene Stückzahl einmal halbiert. Ein älteres Datum in der Ausgabe löst keine weitere Kürzung aus. Montag setzt zurück. Auswertungen bei 7 und 21 Basispunkten je Seite getrennt führen, keine Live- oder Paperaktivierung.
4. Über 52 vollständige Kalenderwochen die Nettoentwicklung, täglichen Schlusswert-Drawdown, Beiträge der drei größten Wochen, tatsächliche Kosten, Datenlücken und Unterschiede zur Basis berichten. Bei lückenhafter Beobachtung oder wenigen abweichenden Entscheidungen bleibt die Aussage begrenzt. Keine automatische Freigabe. Frühere Ziele über 20 % Jahreswachstum und höchstens 20 % Rückgang sind Bewertungsgrößen und kein statistischer Beweis.

## Lokale Schnittstelle

Im Ordner research/ttf300 verarbeitet `python rules.py < input.json` genau einen vom Nutzer bereitgestellten Stichtag ohne Netzwerk. Das JSON enthält folgende Felder.

- day ist der Entscheidungstag als YYYY-MM-DD in UTC.
- dates ist eine aufsteigende lückenlose Liste von Datumsangaben bis einschließlich Vortag, beginnend mindestens 228 Tage vor dem Montag der Entscheidungswoche.
- bars enthält je BTC, ETH, SOL, XRP, ADA, BNB eine Liste von [Open, Close, Basisvolumen] in derselben Reihenfolge wie dates.
- asof ist der Samstag vor dem Montag dieser Woche. hot ist der für diesen Samstag extern geprüfte boolesche TTF70-Wert. Er ist wahr bei positiver Summe der letzten 21 BTCUSDT-Fundingraten bis Samstag und höherem BTC-Open-Interest um 23:55 UTC als sieben Tage zuvor. Der lokale Leser prüft Datum und Typ. Er erhebt keine Rohdaten und kann die rechtzeitige Verfügbarkeit nicht bestätigen.

Die Ausgabe enthält die Wochenzielquoten, Tagesmerkmale und das erste Kürzungsdatum je Variante. Die drei Pfade verwenden dieselben Montagsziele. Für den isolierten Test gelten rules.py SHA-256 2673238f33c58cd9aa9555e25fe7a11e79bde0e5e2521137f5b62dcfda17d54b und die TTF30-Abhängigkeit aus dem im Entwurfs-PR festgehaltenen Git-Stand. Bei Regeländerungen eine eigene neue Serie anlegen.
