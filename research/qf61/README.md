# QF61–69 · Was ändert die gemeinsame ALGO-Position?

[Festlegung #3335](https://github.com/Achi1984/meridian/issues/3335#issuecomment-8250823803) · [QF51-Basis](https://github.com/Achi1984/meridian/tree/565dbbeab422113d575daf38ca2db2eb6a52223c/research/qf51) · [QF70 iOS](https://github.com/Achi1984/meridian/pull/3343)

## QF61–64 · Der Unterschied hängt an einem Einstieg

39 historische Anfragen aus den bekannten Entwicklungsdaten. Jede Seite startet im Modell mit 1.000 USDT. Beide verwenden unveränderte EWMA-Anfragen und die gemeinsame Obergrenze von 10 / 0,055 USDT. U behandelt die Anfragen einzeln. G fasst gleichzeitige ALGO-Anfragen zusammen und sperrt ein zweites Los bis zur Schließung aller Teile. Das Kapital jedes Ausstiegsteils wird zu seinem Modellende wieder frei. WLD bleibt in beiden Varianten im selben Budget.

| USDT, sofern nicht anders angegeben | U einzeln | G gruppiert |
|---|---:|---:|
| Anfragen mit Zuteilung | 38 | 37 |
| Maximale Belegung | 181,82 | 181,82 |
| Summe der Einstiegsnominale | 2.498,70 | 2.405,20 |
| Kapitalbindung in USDT-Stunden | 11.634,23 | 11.447,22 |
| Netto | 14,50 | 14,67 |
| Netto unter Kostenstress | 9,67 | 9,98 |
| Maximaler Rückgang auf Minutenbasis | 7,07 | 6,61 |
| Größter offener Verlust | 2,62 | 2,62 |

Der Zwischenschritt lot begrenzt nur die gleichzeitige ALGO-Anfrage auf den größeren Einzelwunsch. Die gemeinsame Obergrenze bindet bereits, deshalb bleibt das Ergebnis gleich. Erst die Sperre während einer laufenden ALGO-240-Position verhindert einen zusätzlichen ALGO-120-Einstieg am 22.12.2026 um 23:30 UTC. Die 93,50 USDT entfallendes Volumen erklären die volle Nettodifferenz von 0,1657 USDT. Ohne diesen Fall bleibt bei unveränderter übriger Belegung keine Differenz. Keine Evidenz für einen stabilen Renditevorteil.

Nachträgliche Maßstabsprüfung, jeweils beide Seiten auf den kleineren Wert heruntergerechnet. Alle Erträge und Rückgänge skalieren linear, keine neue Handelsregel. Keine gemeinsame Angleichung beider Maße.

| Gleicher Maßstab | Netto U | Netto G | Rückgang U | Rückgang G |
|---|---:|---:|---:|---:|
| Summe der Einstiegsnominale | 13,96 | 14,67 | 6,80 | 6,61 |
| Kapitalbindung über die Zeit | 14,27 | 14,67 | 6,95 | 6,61 |

Auch diese Differenzen hängen an derselben Beobachtung. Die Stunden verwenden die ursprünglichen Belegungsintervalle. Die Bewertung übernimmt QF51 mit Markpreisen, QF41-Ausstiegszeitpunkten und Netto bei Abschluss. Der Stressfall zieht die ausgewiesenen QF31-Kosten zusätzlich anteilig ab. Keine tatsächlichen Fills, keine Schätzung von Verlusten innerhalb der Minute.

## QF65–66 · Liquidität

Einzelszenarien bis zur gemeinsamen Obergrenze für ALGO bzw. bis 100 USDT für WLD, je Seite separat und in ganzen Lots. Zwei zeitlich getrennte OKX-Aufnahmen aus ../qf51/depth.json und den beiden Feldern observations[Instrument].raw aus [TS81](https://github.com/Achi1984/meridian/blob/8bb61beb21c580992b7a96b1a9b40a3a96843d8d/research/ts81/initial.json). Im ersten Import wurden drei Kontozusammenfassungen ohne Buch mitgelesen. Nach dem Abbruch wurden nur die beiden vorhandenen Bücher extrahiert.

ALGO benötigte am Ask je zwei Stufen, am Bid eine bzw. vier. WLD jeweils eine. Maximale gewichtete Abweichung vom besten Preis 2,33 Basispunkte. Beide Proben stammen vom 31.12.2026 und liegen nach den untersuchten Trades. Keine rückwirkenden Ausführungsannahmen. Ein 5-%-Schock plus 50 bp Kosten beansprucht am Limit 10 USDT, bei 10 % sind es 19,09 USDT.

## QF67–69 · Vorwärtsprüfung und Portfolio

forward.registry(now,series) erwartet UTC-Millisekunden und ein Mapping je Wochenbeginn auf gemeinsame Minutenzeilen. test_qf61.fixture zeigt das Schema. Die erste volle Woche beginnt am 04.01.2027, 00 UTC. Frühester vollständiger Vergleich am 11.01.2027. Am 31.12.2026 liegen null Wochen vor. Keine zeitgesteuerte Aktivierung.

Jede abgeschlossene Woche wird erfasst, auch fehlende. Pro Minute dieselbe Quelle, Zeitkette, unabhängige Regelkennungen und U/G-Kontostände ohne Einzahlungen. Offene Ergebnisse werden auf den verbuchten Saldo addiert. Guthaben und Sperrstatus müssen über benachbarte vollständige Wochen konsistent bleiben. Lücken werden nicht aufgefüllt oder zu einer Renditehistorie verkettet. Die Prüfung erwartet qualitätsgeprüfte Schattenbuchungen. Sie kann weder fehlende Rohdaten noch Ausführungsnachweise ersetzen.

G erlaubt nur eine gemeinsame offene ALGO-Kennung. Beide Anteile zählen zum Bruttonominal. Ab 10 USDT Verlust je Basiswert oder zusammen bleibt ein neuer Einstieg bis zur Glattstellung gesperrt. Die iOS-Anzeige bleibt ohne vollständige und zeitgleiche Meldungen inaktiv. Keine Änderungen an Bots oder M19.183.

## Wiederholung

Python 3.11+ mit Standardbibliothek im Ordner research/qf61. allocations.csv enthält je Anfrage die drei Belegungen, comparison.json alle Kennzahlen. Die Eingaben bleiben unverändert.

    python -B -m unittest
    python -B compare.py > /tmp/qf61.json
    cmp comparison.json /tmp/qf61.json

Gegenprüfungen #3336 und #3338. Copilots Referenz auf 88adf5b64c69513ccddd92cbd92d10727479f7da und registry stimmen bei vollständiger, lückenhafter, doppelter, verschobener und regelwidriger Woche überein. Verglichen wurde die Kalenderprüfung.
