# M18.26 · Wann verdiente der ETH/BTC-Short mehr?

**Kein unveränderter Paper-Start.** Das spätere Ergebnis konzentriert sich auf 2025, mehr Gelegenheiten in umsatzschwächeren Kontrakten und höhere Nettogewinne pro eingesetztem USDT. Es lässt sich kein verlässliches Vorzeichen für profitable Wochen oder Monate nachweisen. Die Stichprobe wurde bereits für die Strategieentwicklung verwendet.

[Vorabplan #2582](https://github.com/Achi1984/meridian/issues/2582) · [Korrigierte Grundlage #2581](https://github.com/Achi1984/meridian/pull/2581) · [Claude-Auftrag #2583](https://github.com/Achi1984/meridian/issues/2583)

Stand 26.12.2026. Nur isolierte Entwürfe. Vor jedem Zugriff Datum Europe/Vienna prüfen. Ab 01.01.2027 ohne Auswertung abbrechen. 2027 ist gesperrt. Keine Änderungen an Betrieb, Zeitplänen oder Strategieregeln.

## 1 · Was die zusätzliche Rendite erklärt

Je 1.000 USDT, drei Plätze, Originalreihenfolge und -risiko. M18.23 verkauft Altcoins nach 30-Tage-Verlusten ohne Absicherung, wenn die 24-Stunden-Renditedifferenz ETH minus BTC gegenüber dem Vorfenster gestiegen ist. M13.44 ist die Kontrolle ohne diese letzte Bedingung. Die Kostensätze, Stopps, Teilkäufe und historischen Eintritte entsprechen M18.25. Früh umfasst Einstiege vom 01.12.2021 bis 25.12.2023 UTC, spät vom 01.01.2024 bis 24.11.2026 UTC.

| Kennzahl | Früh | Spät |
|---|---:|---:|
| Kontogewinn in USDT | 65,12 | 295,93 |
| M13.44 in USDT | 74,23 | 70,77 |
| Kalenderwochen einschließlich Leerwochen | 109 | 153 |
| Netto je Kalenderwoche in USDT | 0,60 | 1,93 |
| Signale / gebuchte Trades | 2.259 / 272 | 5.122 / 581 |
| Trades je Woche | 2,50 | 3,80 |
| Mittleres Nominal in USDT | 51,26 | 41,49 |
| Gewinnquote | 54,04 % | 58,35 % |
| Netto je Trade in USDT | 0,24 | 0,51 |
| Netto / Summe aller Einstiegsnominale | 0,47 % | 1,23 % |

**Rechnerische Zerlegung der +230,82 USDT.** Gleiche Gewichtung aller 24 Reihenfolgen, in denen vier Faktoren vom frühen zum späten Wert wechseln (Shapley). Mehr Wochen erklären +54,83, mehr Trades pro Woche +67,25, kleinere Positionen −36,44 und der höhere Nettogewinn je gehandeltem USDT +145,17. Rundungsdifferenzen möglich. Der letzte Faktor schließt die Auswahl der ausgeführten Trades ein. Das ist eine Buchungszerlegung und kein Kausalnachweis.

Eine zweite Rechnung über die Zahlungsströme ergibt +283,27 aus Kursbewegungen, −22,78 durch Funding und −29,67 durch höhere gesamte Handelskosten. Die beiden Rechnungen erklären denselben Unterschied. Der Wochenvorsprung von 1,34 USDT hat ein unbereinigtes 95-%-Blockintervall von −0,96 bis +3,60 (p = 0,249). Der Abstand ist statistisch unsicher.

## 2 · Zusammensetzung und Marktphasen

| Gruppe | Trades früh → spät | Netto früh → spät in USDT | Beitrag der Anzahl | Beitrag je Trade zur Änderung |
|---|---:|---:|---:|---:|
| Rang 31–50 | 58 → 58 | 39,18 → −24,37 | 0,00 | −63,55 |
| Rang 51–100 | 121 → 169 | 8,63 → 73,52 | 12,15 | 52,74 |
| Rang 101–150 | 83 → 152 | 4,90 → 50,00 | 13,39 | 31,71 |
| Rang 151–200 | 10 → 202 | 12,40 → 196,78 | 212,57 | −28,19 |
| BTC-Bulle | 29 → 97 | −16,11 → 94,90 | 14,37 | 96,64 |
| BTC-Bär | 116 → 99 | 51,45 → 82,61 | −10,86 | 42,02 |
| Seitwärts | 127 → 385 | 29,78 → 118,43 | 69,93 | 18,72 |

Ränge und Phasen teilen dasselbe Konto zweimal auf. Die letzten zwei Spalten verwenden den Mittelwert beider Änderungsreihenfolgen. Phasen beruhen auf ±10 % BTC über 30 Tage. Der größte Phasenbeitrag kam aus Shorts in BTC-Bullenphasen (+111,01 USDT). In Seitwärtsphasen überwog die höhere Anzahl.

Bei 151–200 sank das Netto je gebuchtem Trade von 1,24 auf 0,97 USDT. Die frühe Schätzung beruht ausschließlich auf zehn Trades aus 2023. Über 10.000 zufällige Platzvergaben trug diese Gruppe früh 15,95 und spät 124,92 USDT bei. Der gesamte Kandidat erreichte im Mittel 65,95 und 289,78 USDT. Die alphabetische Vergabe beeinflusst die Zuordnung erheblich.

Die modellierte Nettorendite aller gleichgewichteten Signale vor Platzvergabe stieg von 0,31 auf 0,92 %, bei gleichgewichteten Signaltagen von 0,48 auf 1,29 %. Unter den ausgeführten Signalen ohne Größenunterschiede stieg sie von 0,42 auf 1,27 %. Die unbeschränkten Werte sind Einzelsignaldiagnosen ohne Kapitalgrenzen. Sie lassen sich nicht als Kontorenditen handeln.

## 3 · Gewinn- und Verlustperioden

Zuordnung des vollständigen Nettoergebnisses zum UTC-Einstieg. Ein späterer Ausstieg kann außerhalb der Woche oder des Monats liegen. Es handelt sich um Gruppen nach Einstiegsdatum, nicht um realisierte periodische Kontoauszüge.

| Zeitraum | Positiv | Negativ | Leer | Ø positiv | Ø negativ |
|---|---:|---:|---:|---:|---:|
| Wochen früh | 49 | 43 | 17 | 6,92 | −6,37 |
| Wochen spät | 81 | 65 | 7 | 10,04 | −7,95 |
| Monate früh | 12 | 12 | 1 | 15,14 | −9,71 |
| Monate spät | 24 | 11 | 0 | 23,18 | −23,68 |

Spät lag der beste Monat im Juni 2025 (+51,25), der schlechteste im April 2026 (−62,59). Der Durchschnittsverlust negativer Monate überstieg spät den Durchschnittsgewinn positiver Monate. Ausschlaggebend war die Anzahl gewinnender Monate.

| Jahr | Trades | Gewinn alphabetisch | Ø zufällig, spätes Konto |
|---|---:|---:|---:|
| 2021 ab Dezember | 23 | 12,74 | – |
| 2022 | 144 | 48,43 | – |
| 2023 | 105 | 3,95 | – |
| 2024 | 171 | 53,31 | 71,85 |
| 2025 | 205 | 222,04 | 140,12 |
| 2026 bis 24. November | 205 | 20,59 | 77,81 |

2025 liefert 75,03 % des späteren Gewinns, darunter 129,36 USDT aus Rang 151–200. Über die zufälligen Reihenfolgen sind es rund 48 % des mittleren Gewinns. Ohne die gebuchten Beiträge 2025 verbleiben 73,90 USDT, bei doppelten Kosten 41,28. Nach Entfernung der fünf besten Wochen und zehn besten Trades aus dem Rest verbleiben bei doppelten Kosten −131,59 USDT. Das Weglassen eines Jahres ist eine nachträgliche Sensitivität ohne erneute Platzvergabe. Alle drei Auslassungen sind in omit_year.csv enthalten.

## 4 · Bereits vor dem Einstieg sichtbare Unterschiede

Marktmerkmale enden spätestens um 00 UTC am Vortag. Der Einstiegstag ist D. Die erste Buchung eines Zeitabschnitts bestimmt den Beobachtungstag. Zeitgleiche Positionen werden gleich gewichtet. Fehlt bei mindestens einer Position ein Wert, bleibt dieser Abschnitt für das Merkmal leer. Keine Ersetzung durch spätere Beobachtungen. Die Auswahl der ausgeführten Positionen ist erst bei Platzvergabe bekannt. Der Vergleich prüft daher die Informationen für den ersten Einstieg und liefert keine Prognose bereits zum Kalenderbeginn.

| Erster Einstiegstag aktiver Wochen | Früh | Spät |
|---|---:|---:|
| Beobachtete Altcoin-Kontrakte | 155,57 | 410,80 |
| Streuung der 24h-Renditen im Querschnitt | 3,38 % | 5,43 % |
| Volatilität der gehandelten Coins über 14 Tage | 4,74 % | 7,51 % |
| Marktbreite, Anteil positiver Coins | 53,36 % | 51,42 % |
| Relative Rendite der Altcoins zu BTC | −0,07 % | +0,05 % |
| BTC-Rendite über 30 Tage | −3,78 % | +0,92 % |
| Änderung der Renditedifferenz ETH minus BTC | 1,80 Pp. | 1,88 Pp. |
| Gleichzeitige Signale laut historischem Bestand | 7,77 | 10,97 |

Nur die ersten drei Merkmale trennen die Zeiträume nach Mehrfachkorrektur. Die Kontraktzahl überlappt an den Ereignistagen nicht (85–232 gegenüber 233–537). Damit bleibt der Beitrag einer größeren Auswahl gegenüber anderen zeitlichen Veränderungen unbestimmt. Das Angebot misst gelistete Reihen mit ausreichenden historischen Umsätzen und Opens, keine Token-Emission. Relative Rendite dient als Näherung für Rotation. Tatsächliche Kapitalströme fehlen. Gleichzeitige Signale hängen auch vom archivierten Tages-Open ab und sind nur rückblickend vollständig bestimmbar.

**Kein belastbarer Frühindikator.** In profitablen Wochen war die Zunahme der ETH/BTC-Renditedifferenz am ersten Einstiegstag früh um 0,48 und spät um 0,56 Prozentpunkte höher als in Verlustwochen. Für Monate waren es 0,54 und 0,55 Prozentpunkte. Alle vier Richtungen stimmen überein, doch die Vergleiche überlappen und der Kandidat setzt bereits ein positives Vorzeichen voraus. Spät auf Wochenebene ergibt sich p = 0,016 vor Korrektur. Kein Gewinn-Verlust-Vergleich besteht bei gemeinsamer Korrektur über 397 Tests. Aus den Beobachtungen folgt kein neuer Schwellenwert.

**Open Interest ist die wichtigste Einschränkung dieses Befunds.** Nach Ergänzung historischer Messpunkte sind 846 von 853 Buchungen abgedeckt. Bei den ersten Einstiegen der frühen Gewinnmonate war das Open Interest zuvor im Mittel um 3,77 % gestiegen, bei Verlustmonaten um 5,72 % gesunken (je elf Monate). Der Abstand von 9,50 Prozentpunkten besteht bei Holm über die 61 neuen Tests (p = 0,0319), bei gemeinsamer Korrektur über 397 Tests beträgt p = 0,2145. Spät bleiben nur 1,47 Prozentpunkte (p roh = 0,766). Auf Wochenbasis wechselt das Vorzeichen. Der Befund erklärt den späteren Mehrgewinn nicht.

Liquidität ist als Logarithmus des mittleren Tagesumsatzes D−8 bis D−2 eingebunden. Für Funding messen wir die archivierten Raten über die abgeschlossenen 24 Stunden bis D−1, verfügbar für 840 der 853 Kandidatenbuchungen. Die tatsächlich während der Trades verbuchten Raten sind ausschließlich Ergebnisbestandteile. Liquidationsmeldungen für BTC und ETH decken nur 19 Buchungen an elf Tagen ab, beschränkt auf den dritten Kalendertag nach der Zuordnung der Monatsersten. Keine belastbare Aussage für einzelne Altcoins. [Osiris #2541](https://github.com/Achi1984/meridian/pull/2541) erlaubt Erhebung frühestens am 26.12.2026. Der letzte betrachtete Merkmalsstichtag liegt am 23.11.2026. Keine historischen Osiris-Werte mit zeitlich belegtem Empfang gefunden. Aktuelle Daten wurden nicht zurückdatiert.

## 5 · Belastungsproben

| Kandidat, USDT | Früh | Spät |
|---|---:|---:|
| 1× nach beiden Entnahmen | −75,28 | 90,87 |
| 2× vor Entnahmen | 20,95 | 230,38 |
| 2× nach beiden Entnahmen | −102,63 | 37,69 |
| 2× nach beiden Entnahmen, 15 Minuten später | −111,96 | −30,02 |
| 3× vor Entnahmen | −23,14 | 171,96 |
| 3× nach beiden Entnahmen | −138,50 | −9,66 |
| 2× nach beiden Entnahmen, Ø Zufall | −101,69 | −5,49 |

Die Entnahmen entfernen die Vereinigung der fünf besten positiven Einstiegswochen und zehn besten positiven Trades ohne Wiederbelegung. Bei doppelten Kosten bleiben danach früh 0 % und spät 45,94 % der randomisierten Kandidaten positiv. Der frühe Wert −65,46 USDT bei 15 Minuten Verzögerung aus der vorherigen Kurzfassung gilt für einfache Kosten. Alle 0/1/5/15-Minuten-Läufe, Kostenstufen und Einzelentnahmen stehen in stress.csv. Der stärkste spätere Coin ist 0GUSDT. Ohne ihn verbleiben 267,16 USDT. Ohne Juni 2025 sind es 244,68 USDT.

Die Ausführungsgrenzen aus M18.25 bleiben bestehen. 1.290 Beta-Ausfälle, 60 vorzeitige Enden mit Ersatzkurs und 62 ungeklärte Fundingintervalle. 193 frühe Beta-Lücken könnten mit weiteren Daten geschlossen werden, deren damalige Verfügbarkeit nicht belegt ist. Tatsächliche Ausführungen, historische Mindestmengen und eigener Marktimpact sind unbestätigt. Keine neue Börse oder Datenquelle wurde in die Kontologik aufgenommen.

## 6 · Prüfpfad

Je 100.000 zirkuläre Block-Bootstrap-Ziehungen mit vier Kalenderwochen oder zwei Kalendermonaten je Zeitraum, zwei unabhängige Zeitstichproben, gemeinsam gezogene Gewinner- und Verliererbeobachtungen je Zeitreihe. Zweiseitige zentrierte Tests, unbereinigte 95-%-Perzentilintervalle. Bei weniger als zehn Beobachtungen je Seite oder nicht auswertbaren Ziehungen p = 1. Holm über 61 neue und zusätzlich über alle 397 Tests. Die 336 Originaltests beziehen sich auf die Kontovarianten. Die 61 neuen Tests prüfen die Unterschiede der Merkmale und des Wochengewinns. Nachträgliche Aufteilungen nach Jahren, Coins und Teilgruppen sind beschreibend. Keine unabhängige Validierungsperiode.

[Claudes unabhängige Referenz #2584](https://github.com/Achi1984/meridian/pull/2584) bestand 16 Tests. Alle 24 Zerlegungen, 322 Perioden und die Holm-Berechnung über 397 Werte stimmten überein. Das prüft die Rechnung, ohne die Rohdaten oder kausale Erklärungen zu bestätigen.

Die 48 alphabetischen und 120.000 zufälligen Konten (10.000 gepaarte Vergaben pro Zeitraum und Kostenstufe) wurden erneut ausgeführt und mit den M18.25-Dateien byteweise verglichen. Alle 336 vorherigen Tests wurden reproduziert. Technische Abhängigkeiten sind die lokalen historischen Arbeitsbestände der Vorgänger. Im Arbeitsverzeichnis bezeichnet audited25 die korrigierte Ausgabe von scripts/m1825 einschließlich lokaler Zwischenprodukte. Für die Wiederholung erst die Merkmalsprogramme in den jeweiligen Verzeichnissen ausführen. Anschließend aus m1826 mit NumPy und pandas python analysis26.py, python infer26.py, python sensitivity.py und python year26.py. Zur Prüfung der Simulation aus einem neuen Unterordner replay mit bash ../verify.sh. Für die gesonderte Referenz PYTHONPATH=../m1826_reference python check26.py.

- [Marktumfeld](../market26/market.md), [Funding](../fund26/funding.md), [Open Interest und Liquidationen](../oi26/coverage.md).
- [Perioden](periods.csv), [Kontraste](contrasts.csv), [ursprüngliche Tests mit gemeinsamer Korrektur](legacy.csv), [Gewinnzerlegung](decomposition.csv), [Jahresübersicht](years.csv), [Marktphasen und Ränge](mix.csv).
- b = 0/1 früh/spät, rule = 0/1 Basis/Kandidat, c = Kostenfaktor, lag = Verzögerung in Minuten. band 0–3 entspricht aufsteigenden Umsatzrängen, phase 1–3 Bulle/Bär/seitwärts. Alle Renditen in Dezimalschreibweise. In contrasts.csv bedeutet late_early spät minus früh, sonst positive minus negative Gruppen. Unvollständige Messreihen bleiben leer.
