# M18.26 · Vorlaufendes Funding

Für jeden Einstiegstag D wird je USD-M-Kontrakt die Summe der archivierten Binance-Fundingraten nach D−2 00 UTC bis einschließlich D−1 00 UTC berechnet. Die rechte Grenze liegt 24 Stunden vor Einstieg. Positive Werte begünstigen den Short beim jeweiligen Zahlungstermin. Die Dezimalrate in data.csv beschreibt ausschließlich die Vergangenheit. Die im Konto nach dem Einstieg tatsächlich angesetzten Fundingbeträge werden getrennt berechnet.

Das Fenster muss beide Randzeitstempel enthalten. Die Differenzen der Buchungszeiten müssen jeweils dem angegebenen Intervall von 1, 2, 4 oder 8 Stunden entsprechen. Fehlende Monate oder unklare Intervalle werden nicht aufgefüllt. Von 15.278 Pfaden sind 15.152 abgedeckt. Bei 110 fehlt mindestens eine benötigte Monatsdatei im Arbeitsarchiv, bei 16 weicht das Intervall ab. Kein Auftrag entfällt deswegen aus dem Kontolauf.

| Alphabetischer Kandidat bei einfachen Kosten | Verfügbar | Mittel in Basispunkten | Median in Basispunkten |
|---|---:|---:|---:|
| 2021–23 | 266 von 272 | −0,60 | +2,36 |
| 2024–26 | 574 von 581 | −5,52 | +2,86 |

Der spätere Mittelwert ist stärker negativ, während der Median leicht steigt. Das Minimum erreicht spät −452,85 Basispunkte gegenüber früh −74,77. Der Mittelwert allein wäre für ein typisches Signal irreführend. Die Archive belegen die Buchungszeit, die Zustellung an einen konkreten Bot ist nicht verifiziert.

Reproduktion mit python funding.py im Ordner fund26 unter Nutzung des lokalen v44/cache und der M18.25-Arbeitsdaten in audited25. Vor jedem Zugriff Datum Europe/Vienna prüfen, ab 01.01.2027 ohne Auswertung abbrechen.
