# Die ersten 15 Minuten nach der Handelspause

[Vorabplan #2282](https://github.com/Achi1984/meridian/issues/2282#issuecomment-7966643026). Historische Simulation. Keine Variante besteht beide Zeiträume. Die Auswahl der Fragestellung beruht auf früheren Ergebnissen. Keine unabhängige Bestätigung oder Freigabe.

## Montag bis Donnerstag

[Alle 120 Ergebniszeilen](summary.csv). Mittel pro Trade in Basispunkten des Kontraktwerts. NQ ab 24.06.2024, ES ab 23.06.2025, beide bis 08.10.2026. 453 bzw. 261 vollständige Ereignisse. Am 06.10.2026 enthält die NQ-Quelle mindestens einen Kurs während der angenommenen Pause. Dieser Termin entfällt. Die frühen Abschnitte haben unterschiedliche Länge.

| NQ Fortsetzung | n früh / 2026 | Netto früh / 2026 | Doppelt früh / 2026 | Doppelt ohne Top 3 früh / 2026 |
|---|---:|---:|---:|---:|
| ETH | 40 / 31 | −1,19 / +8,36 | −1,78 / +7,90 | −5,62 / +1,00 |
| BTC | 40 / 32 | −0,14 / +7,75 | −0,75 / +7,29 | −4,87 / +0,57 |
| Beide | 32 / 28 | −1,81 / +8,94 | −2,41 / +8,49 | −7,37 / +0,83 |

Die priorisierte NQ-Gegenbewegung bei ETH kommt auf −0,01 / −9,27 bp netto. Die unfiltrierte Fortsetzung besteht nur 2026. Gemeinsame Signale sind eine Teilmenge. Keine Addition. Volumen, OI und rollierende Beta-Bestätigung liefern keinen stabilen Vorteil. Im ES sind die Stichproben zu klein.

Drei abgeschlossene Binance-Spotkerzen von 17:00 bis 17:45 New York. Quotevolumen gegen den Median der vorigen zwölf gültigen Pausen. USD-M Open Interest in Einheiten gegen Pausenbeginn, höchstens 30 Minuten alt. OLS mit Konstante über maximal 26 vorangegangene Sitzungen je Markt ab zwölf Beobachtungen. Ziel ist die Bewegung vom 18:00 Open zum 18:14 Close. Mindestens 10 bp in Kryptorichtung. Einstieg 18:16, Ausstieg 19:16 jeweils zum Minuten-Open. Je Seite 2,50 USD plus zwei Ticks à 0,25 Punkte. Entspricht 25 USD NQ bzw. 55 USD ES für beide Seiten. Modellkosten ohne echte Orderbuchdaten.

## Sonntag separat

[64 Ergebniszeilen](sunday_summary.csv). Panel A aus #2279, 63 ursprüngliche Termine, davon NQ 31 / 24 und ES 16 / 24 vollständig in 2025 / 2026. Leere Felder bedeuten keine Beobachtung. Die ursprünglichen BTC- und ETH-Merkmale stehen in sundays.csv. beta.py und test_beta.py stammen aus #2279. Nur die Futures-Preise und die darauf beruhende Schätzung werden neu aufgebaut. Freitag 16:59 Close, Sonntag 18:00 Open, 19:00 Open bis 22:59 Close. Wie ursprünglich ein Tick und 2,50 USD je Seite. Fenster ohne einen dieser vier Kurse entfallen. Kein Auffüllen mit Tageswerten.

NQ/BTC gegen die erwartete Restbewegung liegt bei +37,94 / +28,30 bp netto aus 1 / 4 Trades. Anders als beim isolierten Austausch des Sonntagspreises ändern sich auch Freitagsschluss und die vorherigen 26 Beta-Beobachtungen. Nach Streichung bleiben 0 / 1 Trades. Zu wenig für eine Entscheidung.

## Reproduktion

[Workflow](../../.github/workflows/pause.yml) prüft vier auf einen Commit festgelegte BARS-Dateien und die Binance-Eingaben per SHA-256. collect.py dokumentiert den separaten Erstabruf von crypto.json. Die vier JSON-Teile enthalten pro Symbol und UTC-Startsekunde die drei Tripel Open, Close, Quotevolumen und zwei OI-Paare aus UTC-Sekunde und Wert. Der Workflow benötigt keinen erneuten Binance-Abruf. Er prüft beide Tabellen und speichert Einzelabrechnungen, Abdeckung und Diagnosen. Durchgehende Anbieterreihen ohne Einzelkontraktgarantie. Spätere Richtung und Kosten sind unbekannt. Die Schwellen sind notwendige Mindestanforderungen, kein Signifikanztest.
