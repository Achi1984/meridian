# Meridian M13.56–60 · OKX Tag 7

Stand 24.12.2026 · [Vorabplan #2378](https://github.com/Achi1984/meridian/issues/2378) · [Claude-Gegenrechnung #2379](https://github.com/Achi1984/meridian/issues/2379)

**Keine Freigabe.** Die Funding-Halbierung verbesserte die Simulation um 18,32 USDT. Nur acht Eingriffe, ein negatives Stressergebnis und fehlende Markpreise reichen für eine Übernahme nicht aus. Alle Beträge betreffen historische Modellrechnungen. Keine Änderung an Diensten oder Konten. 2027 bleibt gesperrt.

## M13.56 · Was ist ein Start?

704 USDT-Swaps aus dem historischen Tardis-Katalog für OKX, einschließlich älterer Symbole. availableSince bedeutet Beginn der erfassten Historie. Kein Vollständigkeitsanspruch. Von diesen lagen 131 außerhalb des Fensters, 190 im Ausschlussfilter und 123 ohne passende Binance-Referenz. Der Vergleich erfasst nur gemeinsame Ticker. Ein Ticker garantiert keine identische wirtschaftliche Identität. Das Alter bezieht sich auf den OKX-Kontrakt.

260 mögliche Paare, davon 93 mit BTC innerhalb ±5 % (Binance-Tagesopens D−31 bis D−1 wie in #2366). Für alle 93 gab es im separaten OKX-Trade-Archiv Transaktionen in der Stunde vor Einstieg. 80 Kalenderdaten stimmen mit OKX-Ankündigungen überein. Fünf Aktien, sechs Vorabmärkte und zwei unbestätigte Fälle wurden ausgesondert. Zwei Migrationen, eine erneute Listung und drei unzureichend belegte Archivpfade entfallen ebenfalls. Bei JUP fehlt ein Monatsarchiv, bei APT eine Minute und bei RDNT der Kerzenpfad. Die Übereinstimmung gilt für UTC-Tage, nicht sekundengenau. Bei GAL, MOVR, NMR, JOE, LQTY und FXS wurde das Jahr 2024 gemäß Veröffentlichungsdatum und Archivtag trotz abweichender Jahresangabe im Text verwendet.

## M13.57 · Short ab 00 Uhr UTC am Startdatum plus sieben Kalendertage

01.12.2021 bis 30.11.2026 UTC, volle 120 Stunden. 74 auswertbare Ereignisse, jeweils 100 USDT nominal, 10 Basispunkte je Seite, vor Funding. Der Mittelwert lag ohne Stopp bei +9,03 USDT und mit 10-%-Stopp bei +3,38 USDT. 36 Stopps und 38 Zeitabläufe. Bei negativem BTC-Vorlauf waren es mit Stopp +3,00 USDT (39 Fälle), sonst +3,79 (35). Das sind einzelne Ereignisse mit Überschneidungen. Der Stopp verwendet das Maximum aus Schwelle, Minutenopen und Folgeopen. Claudes unabhängige Referenz stimmt bei allen 74 Ausstiegen überein. Ein Print beweist keine verfügbare Orderbuchtiefe.

## M13.58 · Vergleich ohne Stopp und vor Funding

| Auswahl | Paare | OKX | Binance | Differenz je 100 USDT |
|---|---:|---:|---:|---:|
| OKX neutral, je eigener Tag 7 | 74 | +9,03 | −9,23 | +18,26 |
| Beide neutral | 43 | +12,80 | +9,46 | +3,34 |
| Identischer Tag 7 | 17 | +17,49 | +17,51 | −0,02 |

Andere Starttage verändern die Marktphasen. Der erste Vergleich belegt keinen Vorteil der Börse. Binance-Werte stammen aus #2329 und wurden gegen Tageskurse geprüft.

## M13.59 · Funding als Näherung

61 von 74 Pfaden mit verwendbarer Zahlungsreihe und gehandeltem Vor-Minuten-Schlusskurs an allen Abrechnungen. 13 bleiben reine Preisvergleiche. Fehlende Daten über den gesamten Zeitraum können die Auswahl rückblickend verzerren. Bei 16 gleichzeitigen Signalen greift die alphabetische Tagesbegrenzung. 45 Trades je 1.000-USDT-Konto mit dem Risikomodell aus half/shared.py. Keine Nachbesetzung anhand der Ergebnisse.

OKX-Raten aus Monatsarchiven, je Zahlung mal Schlusskurs der Vor-Minute geteilt durch Einstieg. Historische Markpreise waren per REST nicht zugänglich. Sichtbare Zeitversätze in Millisekunden stehen in events.csv. Zahlungen gelten im Intervall (Einstieg, Ausstieg]. Bei Sekundenversatz wird die Zahlung erst am nächsten Minutenopen sichtbar. Eine Halbierung ist frühestens am ersten Open strikt nach dem Zeitstempel möglich. Abstände von 1, 2, 4, 6 oder 8 Stunden prüfen Plausibilität, können einzelne fehlende Zahlungen nicht ausschließen. Bei kumuliert −0,5 % des Anfangsnominals einmalig die Hälfte zum nächsten Minutenopen schließen, sofern vor dem Stopp oder Zeitablauf.

| Modell | Ergebnis | Max. Rückgang | 20 bp je Seite | 20 bp ohne fünf beste Wochen |
|---|---:|---:|---:|---:|
| Basis | +104,46 | 3,86 % | +97,68 | −19,86 |
| Halbierung | +122,79 | 2,97 % | +115,54 | −2,89 |

Standardkosten 10 bp je Seite. Bei negativem BTC-Vorlauf verbessert sich die Summe von +36,57 auf +49,78 USDT, sonst von +67,89 auf +73,01. Fünf von acht Eingriffen halfen. Nachträgliche Zerlegung bei festen Basisgrößen ergibt +17,12 direkt und +1,21 aus Folgegrößen (gerundet). Ohne die fünf besten Wochen der direkten Differenz bleiben −2,91. Die Tabellenwerte entfernen dagegen die fünf besten positiven Einstiegswochen je Konto. Keine Neuberechnung der Größen nach dem Entfernen.

## M13.60 · Entscheidung

98 Vorgänger und zwei neue Konten. Vierwochen-Blockbootstrap mit 20.000 Ziehungen wie in registry/register.py. t von 1,56 und 1,85 unter 3, beide korrigierten p-Werte je 1,00 (Holm und Bonferroni). Nur 45 statt mindestens 100 Trades, frühes Teilfenster jeweils −10,03 USDT, beide Stresstests negativ. Fehlende Markpreise und Ausführungsnachweise sperren jede Freigabe zusätzlich. Als Nächstes historische Abrechnungswerte und Tiefe unabhängig belegen. Keine Anpassung der Schwellen.

## Reproduktion

Im Verzeichnis scripts/m13/ok60 mit Python 3.11+, NumPy und pandas. meta.csv, official.csv und flags.csv bleiben eingefroren. meta.py dokumentiert die Erhebung und wird nicht erneut ausgeführt. prints.csv enthält die sortierten Zeilen aus vier Trade-Archivenläufen (Symbol, Tag, Status, Anzahl, aktive Minuten, Kontrakte, Preis mal Kontrakte, Archiv-SHA256). Die acht komprimierten Zwischendateien liegen im [historischen Lauf](https://github.com/Achi1984/meridian/actions/runs/51546908963) mit begrenzter Aufbewahrung. Alternativ aus öffentlichen OKX-Archiven rekonstruieren. In einer Arbeitskopie ausführen.

```sh
python calendar60.py
python binance.py
for i in 0 1 2 3 4 5 6 7; do python pull.py "$i"; done
for i in 0 1 2 3; do python prints.py "$i"; done
LC_ALL=C sort tape[0-3].csv > prints.csv
python study60.py
python attribution.py
python -m unittest discover
git diff --exit-code -- '*.csv' archives.sha256
```

Änderungen an Archiv-Hashes oder Daten zuerst aufklären. Auswertungsdateien sind keine Steuerdateien. Es gibt keinen automatischen Start.
