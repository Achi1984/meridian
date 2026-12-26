# M18.24 · Liquidität und Platzvergabe

**Kein unveränderter Paper-Vorwärtstest.** Isolierte Forschung auf #2573, eingefroren in #2574. Keine Optimierung, zusätzlichen Filter oder Betriebsänderungen. Vor jedem Zugriff Europe/Vienna prüfen, ab 01.01.2027 ohne Auswertung stoppen. Keine Daten aus 2027.

M18.23 ungehedgter Altcoin-Short, Z > 0 (Änderung der 24h-Renditedifferenz ETH minus BTC bis D−1 00 UTC), gegen M13.44 ohne Z. Originalkonto je Lauf 1.000 USDT, drei Plätze. Ränge nach historischem Umsatz, Marktphasen nach BTC-30-Tage-Trend ±10 %. Beiträge stammen aus demselben Konto. Früh 01.12.2021–25.12.2023, spät 01.01.2024–24.11.2026 (Einstiege UTC). Bekannte Stichprobe.

| Mehrgewinn spät 1× in USDT | 31–50 | 51–100 | 101–150 | 151–200 | Alle |
|---|---:|---:|---:|---:|---:|
| Alphabetisch | −34,14 | 37,68 | −8,35 | 249,02 | 244,21 |
| Zufallsmittel | 29,93 | 63,66 | 66,05 | 86,65 | 246,29 |

Die Konzentration hängt stark von der Platzvergabe ab. 99,65 % der Zufallsfolgen liegen bei 151–200 unter der alphabetischen Differenz. 119 direkt verweigerte Buchungen erklären +86,90, 29 weitere entfallene +34,65, 113 neue +120,77 und 92 gemeinsame +6,70 durch Positionsgrößen. Buchungsidentität, keine kausale Attribution. Ohne stärksten Coin bzw. Monat bleiben in dieser Gruppe +225,11 bzw. +217,62 (keine Wiederbelegung). Früh Gesamtunterschied −11,77, im Zufallsmittel −6,96. Nach beiden Entnahmen verbleiben im Kandidaten bei 2× früh −102,63 und spät +54,53, spät bei 15 Minuten Verzögerung −20,63 USDT.

15.127 von 16.568 Ereignissen. 1.290 ohne Beta und 151 weitere Ausfälle. Alle 52 Ereignisse weniger als fünf Kalendertage vor Serienende fehlen. Die Forderung nach vollständigen Zukunftspfaden kann die Stichprobe verzerren. 2.654 enthaltene Ereignisse aus 139 vorzeitig endenden Symbolreihen, 11 Symbole mit langen Lücken. Serienende allein bestätigt kein Delisting. Sieben Enddaten passen zu Binance-Meldungen vom bzw. zum [25.06.24](https://www.binance.com/en/support/announcement/detail/e485541c370240adba3929fded74f269), [09.12.24](https://www.binance.com/en/support/announcement/detail/cfe97d52a8c840d3ba631835b637e9e7) und [14.11.25](https://www.binance.com/en-AE/support/announcement/detail/869c1c15564048e29ae6139578637cd4). Siehe micro.md und venues.md für historische Ausführungsstichproben und Grenzen der Übertragung.

## Reproduktion vor Sperrdatum

Aus diesem Verzeichnis mit lokalen ursprünglichen v44-Archiven, M18.23 context.csv und ledger.csv, Linux, Python mit NumPy und pandas sowie g++ mit OpenMP. Roharchive und temporäre Einzelpfade sind nicht im Entwurf. Nur die Inferenz ist allein aus den aggregierten Wochen vollständig wiederholbar.

```sh
test "$(TZ=Europe/Vienna date +%Y)" -lt 2027 || exit 1
python flags.py
g++ -O3 -march=native -ffp-contract=off -fopenmp random.cpp -o runrandom
OMP_NUM_THREADS=7 ./runrandom 10000
python randomstats.py
python delay.py
python inputs.py
g++ -O3 -ffp-contract=off delayed.cpp -o rundelay
./rundelay > accounts.csv
python study.py
python quality.py
OPENBLAS_NUM_THREADS=2 python inference.py --check
PYTHONPATH=../m1824_reference python crosscheck.py
```

Letzter Schritt mit separater Claude-Referenz #2576. 12 Tests bestanden, Abgleich 23.379 Buchungen, 384 Auswertungen und 336 Holm-Werte. Keine unabhängige Prüfung der Rohdaten oder des gesamten Kontomodells. 3.894 ursprüngliche Buchungen bei 1×/2× abgeglichen.

b=0/1 früh/spät, c=Kostenfaktor auf Handel inklusive Spread und Impact, Funding und Zwangsabschlag unverändert. rule=0/1 Basis/Kandidat. lag in Minuten ab Tagesbeginn, neuer Einstieg und Stopp, Ende fest D+120h. results.csv und costs.csv alphabetisch. r0–r3 aufsteigende Ränge, p1–p3 Bulle, Bär, seitwärts. no5/no10/both entfernen nachträglich die besten fünf positiven Einstiegswochen, zehn positiven Trades oder deren Vereinigung. bridge.csv und effects.csv zerlegen Nettobeiträge. random.csv enthält je 10.000 gepaarte Tagespermutationen (Seeds 18240000–18249999 vor Z), lo/hi sind empirische Quantile. stress.csv R/F Zufallsbasis/Kandidat, A/Z alphabetisch. Tests gemäß #2574, 100.000 zirkuläre Vierwochen-Blöcke als Bootstrap-Replikationen inklusive Leerwochen, zweiseitig, gemeinsame Holm-Korrektur. Drei von 336 bestehen, darunter kein ursprünglicher alphabetischer Gesamtvergleich. Zufallsfolgen sind keine unabhängigen Marktgeschichten.
