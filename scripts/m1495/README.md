# M14.91–95 · Was begrenzt das Risiko junger Shorts?

**Keine der acht Regeln erreicht das vorab definierte Ziel.** Unter 20 % Drawdown im Basislauf und positive Ergebnisse in beiden kombinierten Belastungstests waren gemeinsam gefordert. Keine Änderung an Paperbots oder Vorwärtstests. 2027 ist gesperrt.

[Vorabplan #2459](https://github.com/Achi1984/meridian/issues/2459) · [Claude #2460](https://github.com/Achi1984/meridian/issues/2460) · [Eingaben #2458](../m1490/README.md) · [Zusammenfassung](summary.csv) · [48 Kontoläufe](results.csv) · [Jahresbeiträge](years.csv)

## Vergleich

Je 5.000 USDT Startkapital. Alle Gewinne in USDT. Stress schließt Einstiege 2025 aus, verdoppelt Kosten und entfernt anschließend die fünf besten verbleibenden positiven Einstiegswochen. Stress+ belastet jeden Stopp zusätzlich mit 50 Basispunkten schlechterer Ausführung. Die fünf Wochen werden je Lauf neu bestimmt und ohne Nachbelegung abgezogen.

| Regel und Basisjournal | Trades | Netto | DD % | Ohne 2025 | Stress | Stress+ |
|---|---:|---:|---:|---:|---:|---:|
| [Preis 1.000](price.csv) |1062|10228|40,25|2547|−3474|−5203|
| [Netto 1.000](net.csv) |1068|8786|39,53|2300|−3697|−5466|
| [Netto 250](fixed.csv) |1068|2197|17,21|575|−924|−1367|
| [Variabel](vol.csv) |1068|1328|19,94|474|−977|−1364|
| [Nur D14](D14.csv) |512|721|8,37|155|−574|−721|
| [Nur D30](D30.csv) |500|1353|10,78|543|−314|−463|
| [Nur D60](D60.csv) |490|82|15,13|−531|−1343|−1506|
| [Variabel mit Trailing](trail.csv) |1199|1559|16,90|265|−982|−1590|

## M14.91 · Nettostopp

Der Preisstopp schließt bei 110 % des Einstiegs. Beim Nettostopp ist der Rückkaufpreis zusätzlich auf Einstieg × (1,10 + bisherige Fundinggutschrift als Nominalanteil − Kostensatz) / (1 + Kostensatz) begrenzt. Negative Gutschrift bedeutet Zahlung. Neuberechnung am Stundenanfang. Ausführung beim ersten Erreichen durch das Stundenhoch oder zum schlechteren Open. Der zusätzliche Stressaufschlag gilt erst bei Ausführung. Regulärer Ausstieg nach 120 Stunden. Stundenindex 120 bezeichnet den Zeitablauf.

Bei 1.000 USDT Nominal überschritten 418 von 1.062 Trades mit Preisstopp einen Nettoverlust von 100 USDT. Beim Nettostopp im Basislauf keiner von 1.068. Bei doppelten Kosten und zusätzlichem Aufschlag sind es 494 von 1.070. Das Verlustbudget ist keine Garantie. Der Nettostopp allein reduziert den Drawdown um weniger als einen Prozentpunkt.

## M14.92 · Positionsgröße

Sieben logarithmische Tagesrenditen aus den Opens D−8 bis D−1 liefern die Wurzel des mittleren Quadrats σ. Nominal 250 × 0,05 / σ, begrenzt auf 125 bis 500 USDT, bei σ = 0 gilt 500. Fix und variabel haben im Basislauf dieselben 1.068 Einstiege und Austrittsstunden. Variabel setzt im Mittel 220,27 USDT ein und verliert gegenüber fix rund 869 USDT an Gewinn. Trotz kleinerer mittlerer Größe ist der Drawdown höher.

## M14.93 und M14.94 · Alter und Gewinnsicherung

Die drei separaten Alterskonten verwenden die variable Größe. Wegen frei werdender Plätze sind die Ergebnisse nicht addierbar. D30 bleibt ohne 2025 bei doppelten Kosten und verschlechterter Ausführung zunächst mit 329,79 USDT positiv. Die fünf besten verbleibenden Wochen tragen zusammen 792,82 USDT bei. Ihr Entfall dreht das Ergebnis auf −463,03 USDT. Das ist eine nachträgliche Auswahl unter drei Altersgruppen.

Das Trailing-Konto handelt alle drei Altersstufen. Nach einem abgeschlossenen Stunden-Close von höchstens 90 % des Einstiegs wird ab der Folgestunde ein zusätzlicher Stopp 5 % über dem tiefsten bisherigen Close aktiv. Gegenüber variabel steigt das Netto und der Basis-DD sinkt. Es ändern sich auch Folgeeinstiege. Stress+ verschlechtert sich.

## M14.95 · Grenzen und Reproduktion

Historische USD-M-Stundenkerzen von Dezember 2021 bis November 2026. Nur die 1.648 vollständigen D14/D30/D60-Ereignisse aus der vorigen Untersuchung. Archivbeginn als Proxy für Kontraktalter. Datenlücken und vorzeitig verschwundene Kontrakte können die Auswahl verzerren. Vier Plätze, höchstens einer je Symbol, Reihenfolge nach vorab gemessenem Umsatz und Symbol. Kapitalprüfung anhand bewerteter Equity und gebundener Nominale. 7 oder 14 Basispunkte je Seite. Funding bis einschließlich Austrittszeit. Stunden-Open-Bewertung, Stopps zum nächsten Stundenwechsel im Kontowert sichtbar. Keine Intrastunden-Drawdowns, Marginstaffeln oder Börsenliquidationen. Ergebnisse sind explorativ.

Im Ordner mit Python 3.11+, pandas und numpy ausführen. Eingabeverzeichnisse wie bei M14.90, EXTRA enthält zusätzlich days0.csv bis days7.csv aus #2329. audit95.py prüft die gespeicherten Tabellen auch ohne Roharchive.

    python -m unittest discover
    python run95.py EXTRA LATE HOUR
    python audit95.py

Die unabhängige Referenz prüft 95.494 Kombinationen aus Einstieg, Fundingstand und Kosten. Alle vier ursprünglichen Preisstopp-Läufe ohne zusätzlichen Aufschlag werden gegen #2458 abgeglichen.
