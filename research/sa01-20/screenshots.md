# SA19 · Sieben Seiten „The One-Man Trading Desk“

**Empfehlung für Meridian:** Die Prüfschritte übernehmen. Die BTC-Regel und rückblickend ausgewählte Parameter bleiben außerhalb der aktiven Strategien. Grundlage sind sieben Nutzerbilder, kein unabhängiger Abruf der Binance-Kerzen. Die folgenden Beträge sind nachgerechnete Angaben des Beitrags.

| Blatt | Befund und Verwendung |
|---|---|
| 1 · Rollen | Ideen, Implementierung, Test und unabhängige Ablehnung getrennt dokumentieren. Alle Versuche und den exakten Datenstand mitführen. |
| 2 · Regel | BTC-Spot long nach Stundenschluss über dem Hoch der **vorherigen** 48 Stunden, nächstes Open, Stopp 2 ATR(14), Ziel 4 ATR. Das nächste Open ist nur ein Modellpreis. Bei ALGO zählt der erreichbare Kurs nach Empfang. |
| 3 · Programm | Feste Risikoprüfung, eindeutige Signal-ID und Abgleich nach Neustart sind sinnvoll. Bei Datenlücken keine neuen Einstiege. Ausstiege müssen möglich bleiben. |
| 4 · Labor | 14 von 30 Varianten gewinnen im Entwicklungsfenster, laut Grafik nur drei in beiden Abschnitten. Der Trainingssieger 480 h / 3 ATR endet im separat gestarteten Schlussabschnitt unter dem Startwert von 10.000 USD. Die nachträgliche Auswahl anhand beider Abschnitte verbraucht die Unabhängigkeit des Schlussabschnitts. Der Anhang nennt weitere 150 Varianten. |
| 5 · Backtest | 343 Trades, 32,9 % Treffer, Profitfaktor 0,73 und maximaler Rückgang 26,4 %. Aus 10.000 USD werden 7.622 USD mit Kosten oder 9.976 USD ohne Kosten. Das entspricht −23,78 % bzw. −0,24 %. Die Endwertdifferenz von 2.354 USD enthält auch Folgeeffekte der Positionsgrößen. |
| 6 · Risiko | Größe aus Stoppdistanz und Kosten bestimmen, danach das Nominal begrenzen. Im Beispiel ergeben 50 USD Budget geteilt durch 1.378 USD Verlust je BTC rund 0,0363 BTC. Bei 94.000 USD und 30 % von 10.000 USD sind höchstens 0,0319 BTC zulässig. Rundung nach unten und Kurslücken berücksichtigen. |
| 7 · Betrieb | Fehlende Daten, doppelte Kerzen, Verbindungsabbruch und Neustart mit offener Position testen. Ein Alarm bei ausgebliebenem Bericht braucht einen unabhängigen Beobachter. 30 Tage störungsfreier Betrieb belegen keine Rendite. |

## Plausibilitätskontrolle

Der nachträgliche Gesamtsieger 480 h / 5 ATR endet bei 10.613 USD. Das sind 6,13 % über rund drei Jahre oder rund 2,00 % pro Jahr bei nur 47 Abschlüssen. Er unterschreitet die auf Blatt 7 geforderten mehr als 100 Trades. Die Basisregel liegt selbst vor Kosten unter der rechnerischen Gewinnschwelle von 33,33 % für exakt +2R und −1R. Bei zusätzlichen Kosten von 0,1R pro Abschluss läge diese Schwelle bei 36,67 %. Tatsächliche Kosten in R variieren mit der Stoppdistanz.

**Verlustserien:** Bei unabhängigen Trades mit 67 % Verlustwahrscheinlichkeit verlieren elf fest ausgewählte aufeinanderfolgende Trades mit 0,67 hoch 11 ≈ 1,22 % Wahrscheinlichkeit. Über 343 Trades liegt die Wahrscheinlichkeit mindestens einer solchen Serie bei **75,74 %**. Für die Rechnung startet die gesamte Wahrscheinlichkeit bei Serienlänge null. Nach jedem Trade geht das 0,33-Fache der verbliebenen Masse zurück auf null. Das 0,67-Fache jeder Masse rückt um eine Stelle vor. Ab Länge elf wird die Masse als Treffer gezählt. Reale Trades können voneinander abhängig sein.

Die Anzeige von 86 % Restkapital nach 30 Verlusten mit je 0,5 % Risiko stimmt unter konstanter prozentualer Belastung. Sie illustriert ein Szenario ohne den gleichzeitig vorgeschlagenen 10-%-Handelsstopp. Keine dieser Beispielgrenzen wurde für Meridian aktiviert.
