# MQ11–15 · Warum lief ALGO 240 auf OKX besser?

26. Dezember 2026 · Vorabplan #2602 · isolierter Entwurf auf #2601. Keine Aktivierung, keine Änderung an Konten oder Betriebsabläufen. Daten ab 2027 Europe/Vienna gesperrt.

**Der Abstand entstand fast vollständig aus unterschiedlichen Einstiegen.** 28 der jeweils 37 Abschlüsse hatten denselben Einstiegszeitpunkt. Diese ergaben auf OKX +393,56 und auf Binance +394,09 USDT. Die jeweils neun übrigen Trades brachten +244,03 bzw. −105,48 USDT. Besonders wichtig war das relative Volumen. Die Daten erlauben noch keine Aussage, dass diese Unterschiede künftig wiederkehren.

## MQ11 und MQ12 · Identische Börsenfenster

60 vollständige UTC-Tage, 22.10.–20.12.2026, 5.760 Viertelstunden je Börse mit 180 Funding-Terminen. Erste 100 Kerzen Vorlauf, erste mögliche Order am 23.10. um 01:00 UTC. Pro Konto 1.000 USDT, Long ALGO-Perpetual, eine Position, Nominal höchstens 1.000 USDT und höchstens Kontostand vor Kosten. Gewinne über 1.000 erhöhen das Nominal nicht. Negative Pfade begrenzen die nächste Position. Keine separate Gebührenreserve. Ergebnisse in USDT.

| Signalquelle | Modellpreise und Funding | Trades | Gewinntrades | Netto | Max. DD | 2× Kosten | 2× ohne drei größte Gewinne |
|---|---|---:|---:|---:|---:|---:|---:|
| OKX | OKX | 37 | 26 | +637,59 | 8,97 % | +585,27 | +224,71 |
| Binance | Binance | 37 | 21 | +288,61 | 15,76 % | +236,45 | −96,96 |
| OKX | Binance | 37 | 26 | +639,75 | 8,98 % | +587,43 | +227,63 |
| Binance | OKX | 37 | 21 | +288,29 | 15,71 % | +236,15 | −97,79 |
| Nur gemeinsame Rohsignale | OKX | 32 | 19 | +264,79 | 17,47 % | +219,67 | −114,27 |
| Nur gemeinsame Rohsignale | Binance | 32 | 19 | +267,79 | 17,46 % | +222,65 | −110,76 |

Die 32 Trades entstehen bei neu berechneter Platzbelegung nach Vorauswahl der gemeinsamen Signale. Die 28 oben sind nachträglich übereinstimmende Einstiege der beiden unveränderten Konten. Die Parallelrechnungen belegen keine real erreichbaren Kurse. Die Gebühr einschließlich Slippage ist eine gemeinsame Modellannahme von 7 oder 14 Basispunkten je Seite. Funding zum Open am Abrechnungstermin angenähert, Eintritt exklusiv und Austritt inklusiv. Drawdown auf Basis von Viertelstunden-Eröffnungen, kein Intrabar-Tief. Kein Hebeltest.

### Wie entsteht der Abstand?

- 71 OKX- und 69 Binance-Signale, davon 60 exakt zeitgleich. Bei den 20 einseitigen Signalen scheiterte die andere Börse 15-mal am Volumen, dreimal an der Hoch-Schwelle und je einmal an Kerzenrichtung und Rückgang vom Hoch. Zusätzlich verschieben einzelne frühe Einstiege die spätere Platzbelegung.
- Am 5.12. um 11:00 UTC betrug der Volumenfaktor 1,590 auf OKX und 1,088 auf Binance. Nur OKX überschritt die feste Schwelle von 1,5. Der OKX-Trade brachte +120,99 USDT. Am 4.12. um 13:00 UTC waren beide Signale vorhanden. OKX war noch belegt und Binance verlor 100,78 USDT.
- Ergänzende Diagnose nach Kenntnis der Ergebnisse, keine Auswahlregel. Bei unveränderten OKX-Signalpreisen und OKX-Ausführung reduzierte allein der Wechsel auf Binance-Volumen das Netto von +637,59 auf +300,39. Bei Binance-Signalpreisen und Binance-Ausführung erhöhte OKX-Volumen das Ergebnis von +288,61 auf +626,28. Jede Volumenreihe wird gegen ihren eigenen Median bewertet. Dieses Rechenexperiment misst den Beitrag der Signalregel, keinen kausalen Börsenvorteil.
- Ebenfalls nachträglich geprüft wurde eine starre Verzögerung von 15 Minuten. Netto OKX +669,07 und Binance +426,72. Bei doppelten Kosten ohne die drei größten Gewinne +210,24 und −9,60. Kein Ersatz für historische Orderbuchdaten.
- Auf OKX trug die stärkste Episode +339,74 USDT bei. 16 bzw. 17 gehandelte Episoden sind eine kleine Basis. Episoden entstehen aus Rohsignalen mit weniger als 24 Stunden Abstand zum vorigen Rohsignal. Die Auslassung entfernt Beiträge ohne Neubelegung.

### Zeitliche Einordnung

Bei getrenntem Start im Oktober/November +155,02 auf OKX und +90,68 auf Binance. Vom 1.–20. Dezember +482,56 bzw. +196,60. Fenster werden jeweils mit Vorlauf neu gestartet und nicht addiert. Die beiden Werte vom Dezember haben andere Startgrenzen als MQ09. Der Binance-Jahreslauf vom 1.12.2025 bis 30.11.2026 reproduziert −310,31 USDT bei 155 Abschlüssen und 49,81 % Drawdown. Unter doppelten Kosten mit neu berechneten Mengen −445,18. MQ09 zog zusätzliche Gebühren bei alten Mengen ab. Der Jahresvergleich überschneidet sich mit dem kurzen Vergleich. Für ein gleich langes OKX-Jahr fehlt das Roharchiv.

## MQ13 · War die Marktphase vorher erkennbar?

Im Vergleichsfenster erzielte OKX bei nicht positivem Tagestrend +35,29 je Trade gegenüber +8,56 bei positivem Trend. Binance erzielte +11,20 bzw. +6,54. Im längeren Binance-Jahr waren beide Gruppen negativ (−1,87 bzw. −2,04). Kein Merkmal rechtfertigt eine Umschaltung. Die verfügbare Stichprobe enthält keinen unabhängigen Zukunftstest.

Merkmale aus abgeschlossenen Kerzen vor dem Einstieg. 24h- und 7d-Rendite positiv, Summe quadrierter 15m-Logrenditen über 24h höher als der Tagesdurchschnitt der sieben davorliegenden Tage sowie letzte bereits zurückliegende Fundingrate positiv. Unbekannte Vorläufe nicht gruppiert. Verglichen wird mittlerer Nettobeitrag pro gebuchtem Trade inklusive Kontoeffekten. Das ist keine neue Simulation eines Filters. Nur bei mindestens zehn belegten Wochen je Gruppe zweiseitiger zentrierter zirkulärer Vierwochen-Blockbootstrap mit 50.000 Ziehungen. Holm gemeinsam über 64 Vergleiche, davon 16 prüfbar, sonst Platzhalter p=1. Kein korrigierter Befund. Alle kurzen Fenster unterschreiten das Wochenminimum.

## MQ14 und MQ15 · Risiko und Zuteilung

[MQ14](risk/README.md) prüft 500 USDT maximales Einstiegsnominal je Coin im gemeinsamen Konto. Der maximale Rückgang im Fünf-Coin-Modell sank in den beiden Fenstern von 12,97 auf 7,48 % und von 9,12 auf 4,93 %. Die Gewinne sanken ebenfalls. Kein festes Verlustlimit.

[MQ15](allocation/README.md) vergleicht dieselbe Strategie über 46 Märkte. Dynamisch +5,14 gegenüber +3,33 USDT gleichgewichtet. Bei doppelten Kosten −27,17 bzw. −33,66. Die dynamische Variante hatte weniger Spitzenauslastung. Das Archiv liefert keinen Nachweis für eine Zuteilung zwischen unabhängigen Bots.

## Nachvollziehbarkeit

[Konten](venues/results.csv) · [Signalabweichungen](venues/attribution.csv) · [Volumentausch](venues/swap.csv) · [Verzögerung](venues/delay.csv) · [Merkmale](venues/features.csv) · [Referenz](venues/reference.csv) · [Binance-Daten](venues/mq_binance_sources.md)

Die ursprüngliche MQ09-Regel prüft ein Hoch von mindestens 102 % des Opens vier Kerzen vor Einstieg, eine rote Kerze mit Schluss höchstens 99,5 % des Hochs und 1,5-faches Medianvolumen der 96 vorherigen Kerzen. Einstieg zum nächsten Open, Verkauf 16 Kerzen später vor einem möglichen Neueinstieg. Historische Marktpreise ohne Bestätigung von Empfang, Queue, Spreads oder Mengen. Keine Parameterwahl nach Ergebnis.

OKX-Archiv aus GitHub-Actions-Artefakt 17409008188. Prüfsummen im Code. Unter Python 3.12 mit NumPy aus scripts/mq15/venues vor dem Stichtag ausführen. Für --check zusätzlich scripts/mq15_reference aus #2604 (1a0043f49e600ad12a66f29c4bb44ae32b793ca2) separat bereitstellen. Keine Kopie privater Kontodaten nötig.

    python mq_extract.py /lokal/binance /tmp/mq_binance_full.json
    PYTHONPATH=../../mq15_reference python compare.py /lokal/okx.zip /tmp/mq_binance_full.json --check
    python attribution.py /lokal/okx.zip /tmp/mq_binance_full.json
    python -m unittest -q

Claude berechnete beide Gebühren auf das Einstiegsnominal. Meridian berechnet die Ausstiegsgebühr auf den Ausstiegswert. Die Referenz unterscheidet sich im gemeinsamen Fenster bei normalen Kosten um +0,48 und +0,24 USDT. Mit identischer Gebührenkonvention stimmen alle 894 Buchungen einschließlich Wiederholungen in überlappenden Fenstern und Kostenstufen bis auf Rundung überein. Prüfung der eigenen Signale je Börse, keine unabhängige Bestätigung der Marktdaten oder der Quervergleiche.
