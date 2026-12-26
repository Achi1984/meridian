# MQ08 · BTC-Short-Einstiege vom 28. November bis 21. Dezember 2026

**Kein Filter freigegeben.** Vier der zwölf Trades waren profitabel. Die beiden größten Gewinne, mit Einstiegen nur 21 Stunden auseinander, lieferten zusammen 58,47 USDT. Das übersteigt den Gesamtertrag. Zwei große Gewinne in dieser kurzen Phase lassen sich kaum auf andere Marktphasen übertragen.

| Geschlossene Trades in USDT | Netto | Ohne zwei größte Gewinne | Ohne drei größte Gewinne |
|---|---:|---:|---:|
| Compound | +47,71 | −10,76 | −21,46 |
| Fester Risikobetrag | +47,57 | −10,89 | −21,08 |
| Compound mit nochmals abgezogenen Gebühren | +42,50 | −15,44 | −25,88 |

Gleiche Ein- und Ausstiege, keine neue Positionsberechnung nach Streichungen. Die erste Buchung enthält fünf Stunden mit unbestätigter Funding-Abdeckung. Ohne diesen Trade verbleiben +52,09 USDT im Compound-Modell. Die Größenvarianten sind gepaart.

## Was unterschied die Einstiege?

Gewinner sind Trades mit positivem Compound-Nettoergebnis. Verglichen werden ausschließlich Merkmale der modellierten Einstiege. Die Merkmale wurden rückblickend auf bereits bekannte Kontodaten festgelegt. Keine Schwellen- oder Parametersuche.

| Merkmal | Gewinner | Verlierer | Beobachtungen | Zweiseitiges p |
|---|---:|---:|---:|---:|
| Anteil Samstag oder Sonntag, UTC | 0 % | 50 % | 12 | 0,208 |
| Stunden seit letztem bekannten Short-Einstieg | 58,50 | 43,86 | 11 | 0,615 |
| Preisänderung seit diesem Einstieg | −1,09 % | −2,83 % | 11 | 0,703 |
| Ursprünglicher Stoppabstand zum Modellpreis | 1,80 % | 1,83 % | 8 | 0,929 |

Alle vier Wochenendtrades verloren. Zwei davon stammen vom selben Sonntag. Die geringe Anzahl und die zeitliche Abhängigkeit rechtfertigen keine Wochenendsperre. Der Abstand zum letzten Einstieg nutzt nur zuvor protokollierte Preise. Bei der Variante ohne Fundinglücke wird das erste Ergebnis ausgelassen, sein bekannter Einstieg bleibt in der Preishistorie. Für die ersten vier Trades fehlt ein separat dokumentierter Anfangsstopp. Jüngere Stopps und Ausstiegsinformationen fließen nicht in die Merkmale ein.

Die Tests vergleichen absolute Mittelwertdifferenzen über sämtliche Zuweisungen bei konstanter Gewinnerzahl, einschließlich Bindungen. Vier Tests auf allen Daten und vier nach Ausschluss des Fundingfalls ergeben acht Holm-Werte von 1,00. Das ist eine deskriptive Sensitivitätsprüfung. Austauschbarkeit der Ergebnisse ist bei zeitlich gehäuften Trades unsicher. Bei nur vier Gewinnen lässt sich keine stabile Marktphasen- oder Mehrfaktoranalyse ableiten. Stundenkerzen, OI und Volumen vor dem Einstieg liegen hier nicht vollständig zeitgestempelt vor.

## Ausführbarkeit

11 von 11 genauen Beobachtungszeitstempeln liegen 68,94 bis 69,43 Minuten nach der modellierten Stundeneröffnung, Median 69,12 Minuten. Für den ältesten Einstieg dokumentiert entryKnownBy nur eine Obergrenze von 103,42 Minuten. Das Stundenmodell verarbeitet abgeschlossene Kerzen und legt den Einstieg auf den Eröffnungspreis mit Slippage. Die Zeitdifferenz ist weder eine gemessene Börsenlatenz noch ein Beweis für einen Blick in zukünftige Kursdaten. Zum dokumentierten Beobachtungszeitpunkt ist der frühere Modellpreis als handelbarer Kurs unbelegt. Die Zeitdifferenz ist eine separate Diagnose und kein Einstiegsmerkmal.

## Reproduktion

Im Verzeichnis dieses Dokuments vor 2027 Europe/Vienna ausführen.

    python btc_audit.py
    python -m unittest -q test_btc

Die zwölf Short-Buchungen in ../../mq/input/update.json von 1a9656e29d5c44e6e45ee77a4aebaf6e9f1a9887 stimmen vollständig mit bots.Short.trades in btc-compound-paper.json auf c557c1a65d0923dad178b2d2f274cd99271bd9f9 überein. Aus demselben Stand enthält stops.json die acht Anfangsstopps aus shortExitComparison.pairs mitsamt Einstiegsdaten zum Abgleich. Beide Eingaben sind durch Prüfsummen gebunden. entries.csv enthält Merkmale, Zeitdiagnose und getrennte Ergebnisse. contrasts.csv enthält beide Stichproben mit Korrektur. Keine Daten aus 2027, keine Kontoänderung.
