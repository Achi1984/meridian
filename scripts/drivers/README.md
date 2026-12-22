# Nasdaq nach der Handelspause

[Vorabplan](https://github.com/Achi1984/meridian/issues/2284#issuecomment-7967148055) · [Vergleiche](summary.csv) · [Marktphasen](attribution.csv)

Keine Regel besteht beide Zeiträume. Die 2026 positive Nasdaq-Fortsetzung ohne Kryptosignal hängt an einem einzelnen Tag. Mit BTC und ETH bleibt ein relativer Vorteil, aber nach doppelten Kosten ohne die fünf besten Trades ist auch diese Variante negativ. Historische Exploration mit bereits bekannten Nasdaq-Ergebnissen. Keine Freigabe.

## Was 2026 anders war

Mittel je Trade in Basispunkten des Einstiegswerts nach Kosten. 24.06.2024 bis 08.10.2026, 453 Mo–Do-Termine aus #2283. Alle NQ-Signale ab 10 bp absolut von 18:00 Open bis 18:14 Close in New York. 18:16 bis 19:16 Open, identisch in beiden Richtungen. NQ 25 USD je Roundtrip inklusive zwei Ticks pro Seite.

| NQ Fortsetzung | 2024 | 2025 | 2026 | 2026 doppelt ohne Top 5 |
|---|---:|---:|---:|---:|
| Ohne Filter | −4,65 | −0,35 | +2,67 | −2,86 |
| ETH | −4,47 | +0,06 | +8,36 | −0,12 |
| BTC | −5,38 | +1,84 | +7,75 | −0,55 |
| Beide | −7,52 | +0,42 | +8,94 | −0,46 |

Nachträgliche Sensitivität zum größten Gewinner am 07.04.2026 (+152,65 bp netto). Ohne ihn verbleiben 2026 −0,22 bp ohne Filter und +3,62 bp bei gemeinsamer Bestätigung. Er fällt in die Gruppen sinkender Trend, niedrige Volatilität, außerhalb der Verfallsfenster und ohne CPI/FOMC. Gruppen überschneiden sich. Die Statistik erlaubt keine kausale Zuordnung.

Ohne Kryptofilter, früh gegenüber 2026, liegt das Mittel bei niedriger Volatilität bei −4,94 / +7,47 bp, bei hoher bei −1,19 / −1,95. An CPI- oder Entscheidungstagen −5,07 / +16,29 aus je sieben Signalen. Außerhalb der Verfallsfenster −2,89 / +2,43. Die Zuordnung beruht auf dem 16:59-Schluss gegen 20 gültige Pausen zuvor, Standardabweichung über 20 Pausenrenditen gegen den Median der vorigen 60 Werte und dem 8.–22. der Quartalsendmonate. Fehlender Vorlauf steht separat. Keine lückenlose Tagesvolatilität. Makrodaten aus [BLS](https://www.bls.gov/bls/news-release/cpi.htm) und [Fed](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) nach Veröffentlichungstag, keine Überraschungswerte.

## Leseschlüssel und Reproduktion

- nq.csv enthält die NQ-Zeilen von weekdays.csv aus [#2283](https://github.com/Achi1984/meridian/actions/runs/51163795828). daily.py liefert die unveränderten Filter. In summary.csv bezeichnet plain die jeweilige ungefilterte Richtung. delta_per_opportunity verteilt die Nettodifferenz gegenüber plain auf alle NQ-Gelegenheiten inklusive ausgelassener Trades mit null. Gruppen überlappen. strict=True beschränkt die Auswertung auf positives NQ-Volumen bei 16:59 und durchgehend von 18:00 bis 19:16. Signale bleiben gleich.
- stress verdoppelt die Ausführungskosten. ex5 entfernt jeweils die fünf höchsten Ergebnisse der betreffenden Kostenstufe. Leere Felder bei zu wenig Fällen. Mindestens zehn Long und zehn Short sowie positiver Stress in beiden Richtungen und nach Streichung je Hauptabschnitt 2024–25 und 2026. Keine Signifikanzbehauptung. In attribution.csv beziehen sich Beiträge jeweils auf das gesamte Mittel einer Regel und Periode. without entfernt die betreffende Gruppe.
- Gegenrichtung mit identischen 128 NQ-Zeitpunkten auf BTCUSDT und ETHUSDT (Binance USD-M, 1×). collect.py und marks.py dokumentieren den Abruf von data.binance.vision. perps.json enthält UTC-Einstieg, beide Minuten-Opens und umliegende Funding-Abrechnungen, marks.json den Markpreis zum Minutenanfang der Abrechnung. Je Seite modelliert 5 bp Gebühr und 2 bp Slippage auf den gehandelten Wert. Funding mit Vorzeichen zum Markpreis bei Zahlung im Intervall, ohne Verdopplung. Keine echten Fills. 2026 beide Richtungen beider Coins netto negativ.
- [CI](../../.github/workflows/drivers.yml) prüft fixierte BARS-Hashes, beide Tabellen und Tests. Das Artefakt enthält zusätzlich Einzelabrechnungen, Abdeckung und Merkmale. Die durchgehende NQ-Reihe garantiert keinen Einzelkontrakt. Alte Bots und Vorwärtstests bleiben unberührt.
