# M18.25 · Historische Handelbarkeit

**Kein unveränderter Paper-Vorwärtstest.** Stand 26.12.2026. Nur isolierte Forschung nach #2578 auf #2577, Claude-Referenz #2580. Vor jedem Zugriff Datum Europe/Vienna prüfen. Ab 01.01.2027 ohne Auswertung abbrechen. Keine Daten aus 2027, keine Betriebsänderung.

## Was die Rekonstruktion ändert

Unveränderter ungehedgter Altcoin-Short aus M18.23 mit positiver Veränderung der 24-Stunden-Renditedifferenz ETH minus BTC bis zum Vortag, gegen M13.44 ohne diese Bedingung. 1.000 USDT, drei Plätze, Originalrisiko, Stopps, Teilkäufe, Korrelation und Kontogrenzen. Alle Beträge netto in USDT. Frühe Einstiege 01.12.2021–25.12.2023, späte 01.01.2024–24.11.2026 UTC. Bekannte Historie.

| Kennzahl | Früh M18.24 | Früh M18.25 | Spät M18.24 | Spät M18.25 |
|---|---:|---:|---:|---:|
| Kandidat, alphabetisch | 65,12 | 65,12 | 316,02 | 295,93 |
| Basis, alphabetisch | 76,89 | 74,23 | 71,81 | 70,77 |
| Mehrgewinn alphabetisch | −11,77 | −9,12 | 244,21 | 225,16 |
| Mehrgewinn im Zufallsmittel | −6,96 | −3,72 | 246,29 | 205,00 |
| 2× nach beiden Entnahmen, alphabetisch | −102,63 | −102,63 | 54,53 | 37,69 |

Sieben rekonstruierte Short-Einstiege wurden bei einfachen Kosten in der alphabetischen Kandidatenrechnung gebucht, alle spät. Sie selbst liefern −0,59. Acht weggefallene Trades kosten 29,14. Ein anderer neu belegter Platz bringt −3,21 und Größenänderungen gemeinsamer Trades +12,85. Gesamteffekt −20,09. Die Differenzen beschreiben die verbuchten Kontopfade. Es wäre falsch, nur die sieben zusätzlichen Ergebnisse zu addieren.

| Später Mehrgewinn 1× | 31–50 | 51–100 | 101–150 | 151–200 |
|---|---:|---:|---:|---:|
| Alphabetisch | −33,30 | 48,99 | −22,89 | 232,36 |
| 10.000 Reihenfolgen im Mittel | 25,51 | 66,50 | 47,35 | 65,64 |

Späte alphabetische Differenz bei 1× nach BTC-Phase Bulle +71,48, Bär +84,62, seitwärts +69,06. Ränge und Phasen sind getrennte Beitragsrechnungen im selben Konto. Funding spät für den Kandidaten −23,57, Bruttokursgewinn +385,27. Bei doppelten Kosten und nach Entfernung der fünf besten positiven Einstiegswochen sowie zehn besten positiven Trades bleiben spät 45,94 % der randomisierten Kandidaten positiv, zuvor 64,80 %. Mittel −5,49. Früh 0 %. Mit 15 Minuten Verzögerung bleiben alphabetisch spät −30,02 bei diesem Stress. Bei dreifachen Kosten ohne Verzögerung nach beiden Entnahmen spät −9,66.

100.000 gepaarte zirkuläre Bootstrap-Ziehungen aus Vierwochenblöcken einschließlich Leerwochen und gemeinsame Holm-Korrektur wie #2578. Nur 1 von 336 Vergleichen bleibt unter 5 % (spät Ränge 151–200 bei 1 Minute Verzögerung, einfache Kosten, p korrigiert 0,04032). Am ursprünglichen Zeitpunkt beträgt das korrigierte p spät für das gesamte alphabetische Konto gegenüber der Basis 1,00, im Zufallsmittel 0,13986. Die Zufallsfolgen sind keine neuen Marktgeschichten. Zusätzliche Ausführungsdiagnosen sind deskriptiv.

## Grenzen

- [Beta und Stichprobe](../b25/beta25.md) · 1.290 der 16.568 Ereignisse scheitern mit dem ursprünglichen Datenbestand an der Beta-Voraussetzung. Für 193 frühe Lückenfälle lassen sich später Tageswerte nachweisen. Die damalige Datenzustellung und vollständige Rangbildung lassen sich damit nicht bestätigen.
- [Pfade und Funding](../d25/reconstruction.md) · Alle übrigen 151 Ausfälle rekonstruiert, davon 82 mit positivem Signal. Insgesamt 15.278 Pfade, 60 mit vorzeitigem Ende. Nur tatsächlich archivierte Fundingzahlungen, 62 Fälle mit ungeklärter gemeinsamer Buchungslücke. Die letzte umsatzpositive Minutenöffnung ist ein rückblickender Ersatzwert. Bei einem der sieben zusätzlichen Trades wurde er benötigt. Für FTMUSDT entspricht der Zeitpunkt dem [offiziellen Abrechnungstermin](https://www.binance.com/en-BH/support/announcement/detail/aec6fcbc84b749eeab6690e6bcac2f3d) am 06.01.2025 um 09 UTC. Die verwendeten 0,769 USDT und daraus resultierenden +1,91 USDT sind keine bestätigte Abrechnung.
- [Ausführungen](../q25/quotes.md) · 183 von 184 Teilaufträgen der früheren Stichprobe mit hinreichendem gleichgerichtetem Umsatz binnen einer Minute. Separat zeigen alle 15 Teilaufträge der sieben neuen Positionen ausreichende Transaktionsmengen (extra.csv). Keine Garantie eigener Fills. Historische Mindestmengen, Rundung, eigener Impact sowie durchgehende Geld- und Briefkurse bleiben offen. Die Kontorechnung verwendet weiterhin das eingefrorene Kostenmodell. Preisstress nur für die Stichprobe.
- Claude prüfte die Formeln unabhängig. 8 Tests, 604 zusätzliche Pfadvarianten und 23.481 Nettoabrechnungen stimmen überein. Keine unabhängige Bestätigung der Archive, Rangbildung oder gesamten Kontopfade.

## Nachvollziehen

Aus dem jeweiligen Unterordner mit den lokalen historischen v44-, m1823- und m1824-Arbeitsdaten zuerst in b25 python beta25.py, dann in d25 python reconstruct.py. In m1825 mit Python, pandas, NumPy und g++ unter Linux bash run.sh, python compare.py und python extra.py. Mit der separat ausgecheckten Claude-Referenz zusätzlich PYTHONPATH=../m1825_reference python crosscheck.py. build.py erzeugt die Hilfsprogramme aus den eingefrorenen M18.24-Quellen und erweitert nur den Eingabebestand und die Pfadanzahl. Keine Roharchive im Entwurf. Die Inferenz ist allein aus flags.py, inference.py, meta.csv, weekly0.csv und weekly1.csv mit python inference.py --check prüfbar, wenn tests.csv vorliegt.

b 0/1 früh/spät, c Kostenmultiplikator ohne Funding, lag Verzögerung in Minuten bei festem Ende D+120h bzw. vorzeitigem Archivende, rule 0/1 Basis/Kandidat. r0–r3 Ränge aufsteigend, p1–p3 Bulle/Bär/seitwärts. results.csv alphabetisch, no5/no10/both als nachträgliche Entnahmen ohne Wiederbelegung. random.csv je 10.000 gemeinsame Tagespermutationen vor Signalprüfung je Zeitraum und Kostenstufe. stress.csv R/F Zufallsbasis/Kandidat, A/Z alphabetisch. impact.csv vergleicht Buchungen zur Vorstudie, rebooked.csv zeigt neu aufgenommene Pfade. bridge.csv vergleicht Kandidat und Basis im rekonstruierten Bestand.
