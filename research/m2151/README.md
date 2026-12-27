# M21.51–100 · Trendqualität, relative Stärke und der RE134-Kern

**Die Kombination aus RE134 und einer risikobegrenzten Trendstrategie erfüllt zwei von acht Fällen. Keine Freigabe.** Beide Treffer stammen aus demselben jüngeren Fenster mit größerem Signalabstand. Die Kostenstufen sind keine unabhängigen Wiederholungen. In allen acht Fällen bleibt der maximale Rückgang unter 15 %. Im schwächsten Fall erzielt die Mischung 9,19 % jährlich.

[Vorabplan #2975](https://github.com/Achi1984/meridian/issues/2975). Dieselben vier USD-Märkte wie [M21.01–50](../m21/README.md), keine Parametersuche. Zwei historische Entwicklungsfenster von Januar 2016 bis Dezember 2019 und Januar 2020 bis November 2026. 2027 ist gesperrt. Keine Änderungen am Betrieb.

## 51–60 · Wann setzte sich ein Trend fort?

Für jeden Monat liegen 21 gemeinsame Tageswerte vor. Der letzte davon ist zwei gemeinsame Handelstage vor dem ersten Monatswert bekannt, alternativ drei. Trendqualität ist die Summe der 20 logarithmischen Renditen geteilt durch die Summe ihrer Absolutwerte. Ein stetiger Anstieg ergibt +1, ein stetiger Rückgang −1, eine flache Reihe 0. Das Vorzeichen allein sagt nur, ob der Markt im Beobachtungsfenster gestiegen ist.

[Ergebnisse je Markt](trend.csv) im jüngeren Zeitraum mit zwei Tagen Abstand. Gemessen wird vom ersten bis zum letzten gemeinsamen Tageswert im Entscheidungsmonat, vor Kosten. Die Prozentwerte sind arithmetische Monatsmittel.

| Markt | Monate mit positivem Trend | Danach Ø | Davon positiv | Nach flachem oder negativem Trend Ø |
|---|---:|---:|---:|---:|
| BTC | 45 | +4,46 % | 48,9 % | +2,97 % |
| Gold über GLD | 45 | +1,84 % | 60,0 % | −0,52 % |
| Nasdaq 100 über QQQ | 55 | +1,19 % | 61,8 % | +1,93 % |
| S&P 500 über SPY | 56 | +0,72 % | 66,1 % | +1,90 % |

Bei Gold beträgt die Differenz +2,36 Prozentpunkte, im frühen Fenster dagegen −0,28. Bei BTC ging ein höherer Mittelwert mit einer geringeren Trefferquote einher. Ein positiver Trend allein erwies sich damit als unzuverlässiger allgemeiner Filter.

## 61–70 · Welcher Markt führte?

Die relative Stärke sortiert nach einfacher Gesamtrendite über dieselben 20 Intervalle. Die Effizienz berücksichtigt zusätzlich den Verlauf. Der bisherige Scanner setzt die mittlere absolute Bewegung ins Verhältnis zu den Modellkosten. Gleichstände werden alphabetisch aufgelöst. Alle drei Ranglisten wählen für die Diagnose auch bei negativen Werten einen Erstplatzierten. Der schwächste Markt dient nur dem Vergleich. Es gibt keine Short-Positionen.

| Rangregel ab 2020 | Ø Erster | Ø Letzter | Ø Vorsprung gegenüber Gleichgewicht | Monate über Gleichgewicht |
|---|---:|---:|---:|---:|
| Trendqualität | 4,19 % | −0,05 % | +2,42 Prozentpunkte | 62,7 % |
| Relative Stärke | 3,91 % | 0,61 % | +2,14 Prozentpunkte | 56,6 % |
| Bewegung je Kosteneinheit | 3,78 % | 1,33 % | +2,01 Prozentpunkte | 50,6 % |

[Beide Zeiträume und beide Signalabstände](strength.csv). Die Trendrangfolge wählte im Basisfall 30-mal GLD, je 19-mal BTC und SPY sowie 15-mal QQQ. Der alte Scanner wählte 83-mal BTC. Im früheren Fenster lag der mittlere Vorsprung der Trendrangfolge nur bei 1,09 Prozentpunkten. Das 95-%-Intervall reichte von −2,10 bis +4,60. Die Diagnose enthält weder Kosten noch die Rendite vom vorigen Monatsende bis zur Umschichtung. Die folgenden Kontorechnungen enthalten beides.

## 71–80 · Risikobudget

Jeden Monat wird am ersten gemeinsamen Tageswert umgeschichtet. Die Einzelmarktmodelle halten den jeweiligen Sieger zu 100 %. Bei der Effizienz bleibt das Kapital bei nichtpositivem Höchstwert unverzinst. Die Risikovariante begrenzt zusätzlich den Anteil auf 10 % geteilt durch die annualisierte Stichprobenvolatilität der 20 einfachen Renditen, höchstens 100 %. Bei null oder fehlender Volatilität bleibt das Geld unverzinst. Dieses Ziel garantiert keine Verlustgrenze.

[Alle 64 Kontorechnungen](scores.csv), hier das jüngere Fenster bei einfachen Kosten und zwei Tagen Signalabstand. Getrennte Konten mit jeweils 1.000 USD Startwert, vor Steuern. Jahresrendite geometrisch über die Zahl der Monate, maximaler Rückgang gegenüber dem bisherigen Höchststand einschließlich Startwert.

| Modell | Netto pro Jahr | Max. Rückgang |
|---|---:|---:|
| Gleichgewichtet | 23,67 % | 39,33 % |
| Bewegung je Kosteneinheit, voller Einsatz | 36,32 % | 76,66 % |
| Relative Stärke | 57,53 % | 41,93 % |
| Positive Trendqualität | 43,74 % | 38,34 % |
| Trendqualität mit Risikobudget | 12,50 % | 21,59 % |
| RE134 | 9,59 % | 10,02 % |
| 600 USD Kern plus 400 USD Cash | 6,13 % | 6,16 % |
| 600 USD Kern plus 400 USD Risikovariante | 10,35 % | 12,27 % |

Die Einzelmarkt-Kontrolle setzt den ganzen Betrag auf den Sieger. M21.01–50 hatte diesem Markt nur 40 % zugeteilt. BTC kostet modelliert 0,10 % je Seite, ETFs 0,03 % plus 0,35 USD je Order. Der Stresstest verdoppelt beides. Die Berechnung berücksichtigt Fixkosten bei Umschichtungen und Liquidation, Bruchstücke, keine Kreditaufnahme. ETF-Schlusswerte und BTC-Tageswerte sind zeitversetzt. Sie sind keine synchron ausführbaren Kurse.

## 81–90 · Der Kern und der Satellit

[RE134 und Gebührenprüfung](core81.md). Der Mix startet einmalig mit 60 % Kern und 40 % Satellit, ohne spätere Überträge. Die Anteile verändern sich mit der Wertentwicklung. Der Kern behält seine eigenen Ausführungs- und Zinsregeln. Das zweite Szenario kombiniert einen zusätzlichen Tag Datenabstand für den Satelliten mit der zweiten statt ersten ETF-Eröffnung im Kern. Beide Effekte wirken zusammen. Auf dem gemeinsamen Raster entfällt der 04.09.2020 wegen eines fehlenden Coinbase-Wertes. Wochenend- und zwischenzeitliche Tiefs sind auf diesem Raster nicht vollständig abgebildet.

[Monatliche Werte](ledger.csv) und [Unterschiede der Mischung](mix_timing.csv). Der zusätzliche Signalabstand änderte den Erstplatzierten der Trendrangfolge in 13 von 83 jüngeren Monaten. Im November 2024 stand BTC statt GLD oben, im Dezember 2020 BTC statt SPY. Die kombinierte Monatsrendite bei einfachen Kosten unterschied sich um +4,85 bzw. +4,08 Prozentpunkte. Im Dezember 2018 betrug die Differenz −4,07. Diese Beispiele erklären die Empfindlichkeit. Sie begründen keine nachträgliche Wahl des günstigeren Zeitpunkts.

## 91–100 · Belastbarkeit und Krisen

[Krisen](crisis.csv) im Basisfall. Die Mischung verlor im ersten Quartal 2020 insgesamt 1,70 % bei 9,07 % maximalem Rückgang. RE134 verlor 3,59 % bei 10,02 % Rückgang. Im Jahr 2022 verlor die Mischung 7,74 % bei 9,17 % Rückgang, RE134 allein 6,51 % bei 7,17 %. Jede Krisenmessung beginnt beim letzten Kontowert vor der Krise bzw. beim Startkapital.

[Prüfergebnis](summary.csv). Für die Mischung liegen fünf von acht Jahresrenditen bei mindestens 12 %. Alle acht Rückgänge bleiben unter 15 %. Ohne die fünf besten positiven Monatsgewinne in USD bleiben mindestens 219,95 USD übrig, ohne die restlichen Positionen neu zu dimensionieren. Nur zwei von acht unteren Intervallgrenzen sind positiv. Keine Variante besteht alle acht Fälle. Bei Referenzen ist der Vorsprung gegenüber sich selbst definitionsgemäß null.

Die monatlichen Nettorenditedifferenzen werden 10.000-mal paarweise mit Zurücklegen gezogen, Startwert 2151. Die 2,5- und 97,5-Perzentile stehen in Prozentpunkten pro Monat. Einzelstrategien werden mit der Gleichgewichtung verglichen, die Mischung mit RE134. Im jüngeren Basisfall beträgt der mittlere Vorteil der Mischung +0,061 Prozentpunkte, das Intervall −0,147 bis +0,266. Abhängigkeiten über Monatsgrenzen und Mehrfachvergleiche begrenzen die Aussagekraft. Beide Fenster waren bereits aus früherer Forschung bekannt.

## Reproduktion

Python 3.11 mit NumPy, pandas und PyArrow. DATA ist der absolute Pfad zum archivierten Ordner research/re131140 aus #2898 einschließlich Vorgängermodulen und Marktdaten. Im Modulordner ausführen. Die temporären Einzelbeobachtungen und Orderlisten dienen dem Abgleich und werden anschließend gelöscht.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #2976](https://github.com/Achi1984/meridian/actions/runs/52110328533) berechnet 1.048 Kombinationen aus Markt, Monat und Signalabstand unabhängig. [Copilot #2978](https://github.com/Achi1984/meridian/pull/2978) prüft 262 Zielgewichtungen. Die Referenzen nutzen dieselben Eingaben. verify.py prüft außerdem die Abrechnung der Orders, die Endwerte und die Monatsstatistik.
