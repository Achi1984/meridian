# M18.27 · Buchungen nach Ausstiegsgrund

Unveränderter Short, alphabetisch, einfache Kosten, Einstieg ohne Verzögerung. Zuordnung zum Einstiegsjahr UTC. Der frühe Abschnitt beginnt am 01.12.2021, der späte endet bei Einstiegen am 24.11.2026. Netto in USDT einschließlich Kosten und Funding. Die Gruppen ergeben sich erst nach dem Einstieg.

| Ausstiegsgrund | 2025 Anzahl | 2025 netto | 2026 Anzahl | 2026 netto | Differenz 2025 minus 2026 |
|---|---:|---:|---:|---:|---:|
| Initialer Stopp | 48 | −284,07 | 61 | −319,90 | +35,82 |
| Nachgezogener Stopp | 39 | 178,81 | 27 | 119,29 | +59,52 |
| Zeitablauf | 117 | 325,38 | 117 | 221,19 | +104,20 |
| Vorzeitiges Serienende | 1 | 1,91 | 0 | 0,00 | +1,91 |
| Insgesamt | 205 | 222,04 | 205 | 20,59 | +201,45 |

Differenzen aus ungerundeten Beträgen. Der Zeitablauf erklärt rechnerisch rund 52 % des Unterschieds bei gleicher Anzahl. Für das vorzeitige Ende FTMUSDT wird der unveränderte Ersatzkurs aus M18.25 verwendet. Die tatsächliche Abrechnung ist nicht belegt.

## Teilkäufe

| Einstiegsjahr | Trades mit Teilkauf | Teilkauf netto | Zweite Hälfte netto | Trades ohne Teilkauf | Netto ohne Teilkauf |
|---|---:|---:|---:|---:|---:|
| 2021 | 9 | 23,25 | 22,54 | 14 | −33,05 |
| 2022 | 54 | 136,84 | 128,01 | 90 | −216,42 |
| 2023 | 28 | 72,54 | 91,74 | 77 | −160,32 |
| 2024 | 63 | 145,04 | 137,14 | 108 | −228,87 |
| 2025 | 81 | 220,46 | 212,55 | 124 | −210,97 |
| 2026 | 64 | 161,99 | 147,55 | 141 | −288,96 |

Die beiden Tabellen beschreiben dieselben Buchungen. Der Teilkauf setzt bereits einen günstigen Kursverlauf voraus. Die Trennung kann deshalb keine Wirksamkeit des Teilkaufs als Handelsregel belegen. Die Spalte „Netto ohne Teilkauf“ umfasst nur Buchungen, bei denen die Regel nicht ausgelöst wurde.

Bei den Trades mit Teilkauf änderte sich der mittlere Nettoertrag von 5,35 auf 4,84 USDT, bei den übrigen von −1,70 auf −2,05 USDT. Die symmetrische Zerlegung der Differenz 2025 minus 2026 ergibt +118,43 USDT durch die Verschiebung um 17 Trades zwischen den Gruppen und +36,91 bzw. +46,10 USDT durch die veränderten Mittelwerte innerhalb beider Gruppen. Je Gruppe entspricht der Stückzahleffekt der Differenz der Anzahlen mal dem Mittel beider Durchschnittserträge. Der Ertragseffekt ist die Differenz der Durchschnittserträge mal der mittleren Anzahl.

## Reproduktion

Vor jedem Zugriff Datum in Europe/Vienna prüfen. Ab 01.01.2027 ohne Auswertung abbrechen. Nur Offline-Rechnung über python exits.py mit den ursprünglichen Arbeitsdaten v44, d25 und audited25 (lokaler Ausgabeordner des Forschungsentwurfs M18.25). Die Datei data.csv enthält je Signal-ID genau eine Buchung. Die Klassifikation prüft die tatsächliche Schwellenberührung im Minutenhoch einschließlich der letzten zulässigen Minute. Initialer Stopp (stop), nachgezogener Stopp (trail), Haltedauer 120 Stunden (time), vorzeitiges Ende (end). t und half_min sind Minuten ab Einstieg, half markiert den halben Rückkauf. Die Kosten umfassen anteilige Ein- und Ausstiegskosten je Teilmenge, Funding bis zum jeweiligen Ausstieg. rest_net enthält bei fehlendem Teilkauf den gesamten Trade. partial_net plus rest_net entspricht gross plus fund minus cost. Alle 853 ursprünglichen Nettobuchungen und sämtliche Ausstiegszeitpunkte und Preise wurden abgeglichen.
