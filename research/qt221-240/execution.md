# QT231–240 · Ausführung und gemeinsames Modellbudget

[Auftrag #3540](https://github.com/Achi1984/meridian/issues/3540) · Modellrechnung für BTC-USDT und ALGO-USDT am Spotmarkt. Es gibt keine Börsenanmeldung und keine Orderfunktion.

## QT231–235 · Wie teuer ist die Ausführung?

Bei einem simulierten Kauf verteilt `simulate` 1.000 USDT vor Gebühren auf die Briefseite in aufsteigender Preisfolge. Der spätere Verkauf verbraucht für exakt dieselbe Basismenge die Geldseite in absteigender Preisfolge. Die erste und letzte Stufe dürfen teilweise genutzt werden. Die Rechenmenge ist kontinuierlich, ohne Losrundung. Fehlt auf einer Seite sichtbare Menge, bleibt das Ergebnis offen. Preise und Mengen müssen endlich und positiv sein, die Preise strikt geordnet.

Der Durchschnittspreis je Seite ist der jeweilige Umsatz geteilt durch die Basismenge. `slippage_bp` addiert die relativen Verschlechterungen gegenüber dem besten Briefkurs beim Kauf und dem besten Geldkurs beim Verkauf. Die Nettorendite ergibt sich aus dem Verkaufserlös abzüglich Kaufbetrag und beider Gebühren, geteilt durch den Kaufbetrag. Spread und Tiefenkosten sind damit bereits enthalten. 10 Basispunkte je Seite sind eine Annahme für die Hauptrechnung, 20 ein Belastungstest. Die tatsächliche Gebührenstufe ist unbekannt. Die Spotrechnung enthält kein Funding.

Beispiel mit künstlichen Daten · 10 Einheiten zu je 100 gekauft und später zu 99 verkauft ergeben bei 10 Basispunkten je Seite einen Verlust von 11,99 USDT. Das Beispiel enthält keinen zusätzlichen Abzug für den Spread. Ein sichtbares Buch belegt keine tatsächliche Ausführung.

## QT236–240 · Was begrenzt das Modellrisiko?

Der separate Lauf liest erst ab dem 3. April 2027 um 00:00 UTC eine vollständige CSV mit Minutengrenzen vom 3. Januar bis einschließlich 2. April 2027. Aufruf im Paketverzeichnis mit `python execution.py datei.csv`. Erwartet werden die Spalten `minute`, `algo_net`, `btc_net`, `exit_ms` und `valid`. Zeiten sind Unix-Millisekunden in UTC, Renditen Dezimalzahlen nach Kosten, Gültigkeit 0 oder 1. Auslassungen müssen als ungültige Zeilen erscheinen, fehlende Minuten führen zum Abbruch. Vor der Interpretation zusätzlich die Abdeckungsprüfung aus BTC51–60 anwenden.

- **QT236** · Nur vor der jeweiligen Entscheidung abgeschlossene Referenzgeschäfte zählen, einschließlich Verlusten und nicht finanzierten Modellpositionen. Für jedes Instrument werden mindestens 30 gültige Beobachtungen benötigt. Die ersten 30 Tage bilden ausschließlich die Anfangshistorie.
- **QT237** · Die Quote maximiert die historische Summe von log(1 + Quote × Nettorendite) zwischen null und eins. Bei nicht positivem Mittelwert bleibt sie null. Die Modellquote beträgt ein Viertel des Optimums mal n/(n+30). Die Aktualisierung aus vergangenen Abschlüssen betrifft nur die separate Kontodiagnose. Die Prognosemodelle in BTC51–60 bleiben unverändert.
- **QT238** · Ausgangskapital 1.000 USDT. Einsatz je Instrument maximal Modellquote mal dem kleineren Wert aus Eigenkapital und 1.000 USDT. Gemeinsames reserviertes Nominal höchstens 25 % des realisierten Kapitals bei Zuteilung. ALGO hat Vorrang. Offene Positionen blockieren einen zweiten Einsatz im selben Instrument. Die Rechnung skaliert das Ergebnis der 1.000-USDT-Referenz linear. Kleine Orders könnten andere Ausführungskosten haben.
- **QT239** · Bei 1 % realisiertem Tagesverlust erfolgt bis zum nächsten UTC-Tag kein neuer Einsatz. 10 % Rückgang seit dem Hoch sperren dauerhaft. Offene Positionen laufen aus. Ein Verkauf genau auf einer Entscheidungsgrenze fließt erst in die nächste Entscheidung ein. Zwischenzeitliche Buchverluste werden nicht gemessen.
- **QT240** · Zuteilungen beginnen nach der ersten Grenze des Auswertungszeitraums am 2. Februar und enden vor den letzten zwei Minuten. Fehlt für eine zugeteilte Position das spätere Ergebnis, liefert der Lauf einen Abbruchstatus ohne Endvermögen. Es handelt sich um eine hypothetische Diagnose der Risikoregeln, keine aus einem Prognosesignal abgeleitete Strategie.

Acht lokale Tests mit synthetischen Eingaben laufen über `python -m unittest test_execution`. Es liegen keine Ergebnisse des 90-Tage-Zeitraums vor.
