# BTC61–70 · Was bewirkt der Hebel bei ALGO 120?

[Festlegung #3548](https://github.com/Achi1984/meridian/issues/3548) · [Jahresergebnisse](years70.csv) · [Markpreisquellen](marks.txt)

**Ergebnis** · Keine Freigabe. Bei jeweils 100 USDT neuer Modellmargin pro Signal sind über alle 429 freigegebenen Fälle sämtliche Summen negativ. Auch beim ungefilterten Vergleich über 850 Fälle bleiben alle sechs Summen negativ. Diese Addition unabhängiger Fälle ist keine Kontokurve.

| Hebel | Long USDT | Short USDT | Long / Short Stressfälle | Long / Short bei 14 bp in USDT |
|---|---:|---:|---:|---:|
| 3× | −229,44 | −130,86 | 0 / 0 | −409,58 / −311,00 |
| 5× | −470,10 | −208,98 | 3 / 1 | −768,39 / −508,45 |
| 10× | −654,30 | −433,41 | 6 / 7 | −1.246,88 / −1.023,62 |

## BTC61–63 · Stichprobe und Zeit

Bereits ausgewertete [BTC31–40](../btc31-40/README.md)-Zeiträume Januar bis November 2022 bis 2026, jeweils separat. Binance USD-M ALGOUSDT. Auf das Signal folgt eine Minute später die Minutenöffnung und 120 Minuten danach der Ausstieg. BTC-Regime vor der Signalzeit, aufwärts gleich state=1. Short ist eine Gegenprobe zu identischen Zeitpunkten, kein eigenständiges Short-Signal bei fallendem BTC. Keine Auswahl nach Ertrag. Keine neue unabhängige Testperiode.

Vier frühere Ausschlüsse bleiben bestehen. Die 55 zusätzlichen Markpreisarchive enthalten zusammen 4.327 fehlende Minuten. Nur ein weiteres Geschäft ist betroffen, am 2. Oktober 2022 um 00:45 UTC ohne BTC-Freigabe. Alle Varianten verzichten auf dieses Geschäft. Keine Interpolation. Ungefiltert 850, gefiltert 429. Die Märkte und Zeitfenster unterscheiden sich vom separaten OKX-Spotversuch.

## BTC64–67 · Kosten und Stress

7 bzw. 14 Basispunkte je Seite auf den jeweiligen Umsatz als kombinierte Kostenannahme für Gebühren und Ausführung. Historisches Funding nach Einstieg bis einschließlich Ausstieg mit dem jeweiligen ALGO-Handelspreis zur Abrechnung als Näherung. Die ungehebelte Long-Rechnung wird je Fall gegen BTC40 abgeglichen. Der Short kehrt die Vorzeichen von Kursänderung und Funding um, beide Seiten zahlen Kosten.

Für Long zählt je Minute das Markpreistief, für Short das Hoch, am Ausstieg nur die Eröffnung. Bei Restmargin einschließlich Kosten und Funding von höchstens 1 % des aktuellen Markwerts wird der volle Verlust der isolierten Margin angesetzt. Die 1 % sind ein Stresspuffer. Die Simulation bildet weder die historische Börsenstaffel noch den tatsächlichen Liquidationsablauf, Losgrößen oder ausführbare Tiefe ab. Siehe [Binance Markpreis](https://www.binance.com/en-TR/support/faq/detail/360033525071).

## BTC68–70 · Gleicher Einsatz, Kelly und Gegenprüfung

Bei fixen 300 USDT Nominal sinkt die Margin mit dem Hebel. Long ergibt für 3×, 5× und 10× insgesamt −229,44 / −282,06 / −196,29 USDT. Unterschiede bei gleichem Nominal entstehen durch das Verlustmodell. Es kann einen Teil großer Verluste abschneiden und auch spätere Erholungen verhindern.

Viertel-Kelly schätzt pro Jahr und Variante ab 30 strikt abgeschlossenen Referenzfällen, multipliziert mit n/(n+30) und begrenzt das Nominal auf 25 % des Kapitals. Keine gemeinsame Belegung über Varianten. Rückgang nur auf realisierten Ständen. Long 3× mit Filter nutzt 18 von 429 Fällen, davon vier 2024 (−0,56 %) und 14 im Jahr 2026 (+3,23 %). In drei Zeiträumen bleibt das Kapital vollständig ungenutzt. Das reicht nicht als belastbarer Nachweis.

Im vollständigen Checkout mit Python 3.11+, NumPy, pandas und curl `sh research/btc61-70/run.sh`. Die geprüften Archive werden bei Bedarf in research/btc31-40/data geladen. Fünf Tests. Optional für check_refs70.py die Referenzdateien aus [Claude #3549](https://github.com/Achi1984/meridian/actions/runs/53161972368) und [Copilot #3551](https://github.com/Achi1984/meridian/pull/3551) Stand f2be7dfc55e1c7e94752a9815e256f2fd1676bf7 in den PYTHONPATH aufnehmen. 5.000 Ertrags- und 5.000 Stressvergleiche bestanden.
