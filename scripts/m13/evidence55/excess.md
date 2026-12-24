# M13.53 · Die 15 Überschreitungen im kombinierten Konto

Bei 128 abgeschlossenen Positionen lagen 15 Nettoverluste über dem Plan. Alle 15 endeten am Stopp. Zusammen verloren sie 87,74 USDT bei einem vorgesehenen Risiko von 83,75 USDT. Die fünf größten Überschreitungen verursachten 73,72 % des Mehrverlusts.

| Beitrag relativ zur vollständigen Deckung am geplanten Stopp | USDT |
|---|---:|
| Schlechterer Stoppkurs auf die verbleibende Menge | +6,1883 |
| Früherer Rückkauf der geschlossenen Hälfte bei FHE | −2,2690 |
| Zusätzliche Ausführungskosten auf die Kursdifferenzen | +0,0039 |
| Funding nach Gutschriften | +0,0700 |
| **Mehrverlust** | **3,9932** |

Bei FHEUSDT griff die Squeeze-Halbierung nach 601 Minuten. Auf die Restposition entfielen 3,12 USDT Kursabweichung über dem Stopp. Nach dem früheren Teilrückkauf, Kosten und Funding blieb der Verlust 0,84 USDT über Plan. Bei den übrigen 14 Fällen gab es vor dem Stopp keine Halbierung. DOSUSDT und GIGGLEUSDT überschritten den Plan ausschließlich durch Funding. Die Aufteilung ist eine Buchungsidentität der ausgewählten 15 Fälle. Sie misst keinen separaten Gesamtnutzen der Schutzregeln.

## Kontrolle

Im Verzeichnis evidence55 mit Python 3.10 oder höher ausführen.

    python -B -m unittest test_excess
    python -B excess.py

Der Prüfer übernimmt aus den 14 Teilen von guard50/fills nur die Auswahl der Kombination im Standardlauf und die Anfangsgröße als Simulationsvorgaben. Er rekonstruiert aus den Tageskursen, sieben Tagen nach Listing beginnenden Minutenpfaden und den Funding-Rohdaten die Ausstiege aller 128 Fälle. Beim Teilrückkauf zählt eine gleichzeitige Fundingbuchung noch zur vollen Menge. Das Planrisiko beträgt 10 % des Anfangsnominals plus 10 Basispunkte auf Einstieg und geplanten Ausstieg. Der Vergleich prüft Ausstiegsminute, Grund, Halbierung, Kosten, Funding und Netto. Alle 15 Abweichungen sind in excess.csv enthalten. Eingaben wie in M13.50, Ende vor dem 1. Dezember 2026 UTC.
