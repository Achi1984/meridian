# Meridian M13.41–45 · Historische Prüfung

**Entscheidung am 24.12.2026**  
Keine Paperfreigabe. Die Halbierung ist der bevorzugte Kandidat für weitere Forschung. Sie hat im Vergleich den geringsten maximalen Rückgang und den größten Überschuss im kombinierten Stresstest. Die Basis erzielt den höchsten Gewinn im Standardszenario. Keines der beiden neuen Konten erreicht die statistischen Schwellen. Die Übertragbarkeit auf OKX ist offen.

## M13.41 und M13.44 · Kontovergleich

Je 1.000 USDT Startkapital, 01.12.2021 bis 30.11.2026 UTC. Gewinne sind über den Gesamtzeitraum kumuliert. Die Spalte Stress zeigt den zweiten Lauf mit 20 statt 10 Basispunkten je Seite nach Abzug der fünf besten Einstiegswochen dieses Laufs bei unveränderten Größen.

| Konto | Abschlüsse | Netto USDT | Max. Rückgang | Schlechtester Trade USDT | Über Plan | Stress USDT |
|---|---:|---:|---:|---:|---:|---:|
| Tag 7 Basis | 138 | 250,76 | 5,50 % | −12,80 | 36 | 52,85 |
| Tag 7 kompletter Ausstieg bei Alarm | 141 | 177,81 | 4,77 % | −9,15 | 19 | 33,89 |
| Tag 7 Halbierung bei Alarm | 138 | 223,07 | 3,44 % | −9,48 | 19 | 59,53 |
| Tag 7 Basis plus Tag 60 MP | 237 | 243,74 | 5,88 % | −12,97 | 51 | 37,77 |

Beim ersten ausführbaren Alarm wurden 78 Positionen halbiert. Nach mindestens 5 Prozent Anstieg über 60 Minuten und mindestens verdoppeltem Umsatz der letzten 15 Minuten gegenüber den 15 davor greift die Reduktion am Folgeopen. Ein gleichzeitiger Stopp hat Vorrang. Die verbleibende Hälfte behält den ursprünglichen Stopp und die Zeitgrenze. Kein Wiederaufbau. Funding zum Reduktionszeitpunkt zählt noch für die volle Menge. Die Halbierung kostet gegenüber der Basis 27,70 USDT und vermindert die Zahl der Überschreitungen um 17. Bei doppelten Kosten vor Wochenabzug bleiben 202,46 USDT.

Das gemeinsame Konto verwendet die unveränderte Tag-7-Basis bei BTC seitwärts und Tag 60 MP bei BTC unter −5 % im 30-Tage-Fenster. MP nutzt den Volatilitätsstopp und schließt bei Erreichen der Gewinnschwelle die halbe Menge. Von 168 Tag-60-Kandidaten fehlen sechs im auswertbaren Bestand. 162 gehen in die Auswahl. Von 237 Abschlüssen stammen 100 aus Tag 60 mit +25,06 USDT. Belegung und Positionsgrößen ändern sich durch die gemeinsame Kasse. Gegenüber der Basis sinkt das Gesamtergebnis um 7,02 USDT.

Ein neuer Einstieg pro UTC-Tag in alphabetischer Reihenfolge, drei Plätze, 0,5 % anfängliches Planrisiko inkl. Kosten und maximal 100 USDT nominal. Das ursprüngliche Risikobudget und der Platz bleiben bis zum Schluss belegt. Zwischen Tag-60-Positionen gilt eine absolute Korrelationsgrenze von 0,70. Weitere Regeln und Grenzen siehe ../seven/README.md und ../neighbors/engine.md. Keine Modellierung realer Ausführungswarteschlangen, Markpreisliquidationen oder Intraminuten-Kontotiefs.

## M13.42 · Risiko über Plan

Die 36 betroffenen Basisabschlüsse überschritten das Budget um 24,58 USDT. 64,9 % entfielen auf Stoppüberschreitungen samt Mehrgebühren und 35,1 % auf Funding nach Gutschriften. Die fünf größten Fälle verursachten 60,95 % der Summe. Die genaue Zuordnung steht in [excess.md](excess.md) und [excess.csv](excess.csv). Die Überprüfung von Tagesstopp, Drawdown-Sperre und Liquidation in ../seven/check40.py berücksichtigt auch Gleichstand mit dem geplanten Ausstieg und die Liquidationsstrafe. Den Zeitpunkt einer Kontosperre liefert der Simulator.

## M13.43 · Grenzen der OKX-Prüfung

Die Abfrage der letzten vollständigen Handelsstunde vor Einstieg für den jeweiligen USDT-Swap ergab im [ersten Lauf](https://github.com/Achi1984/meridian/actions/runs/51541462368) 185 HTTP-403-Antworten. Der [EU-Lauf](https://github.com/Achi1984/meridian/actions/runs/51541717410) stoppte nach dem ersten 403. Die Null in den Bestätigungszählern von liquidity.csv bedeutet fehlende Evidenz. Es gibt keine Aussage darüber, wie viele Kontrakte handelbar waren. Ein positives bestätigtes Stundenvolumen und ein Anteil von höchstens 0,1 % wären die geplante Vorprüfung. Ein Symbolgleichlauf wäre allein noch kein Nachweis identischer Kontrakte, Listingtage oder Ausführung.

Als Gebührenszenario dienen 5 Basispunkte Taker je Seite nach dem [OKX-Rechenbeispiel](https://www.okx.com/en-eu/help/okx-x-perps-eea-fees-overview). Der tatsächliche Kontotarif ist unbekannt. Dazu kommen modellierte 5 bzw. 15 Basispunkte je Seite für die Ausführung. In der Halbierungsvariante entfallen im Standardlauf 7,49 USDT auf die Gebühr und 7,49 auf angenommene Ausführungskosten. Funding von −19,68 USDT stammt aus dem Binance-Archiv. Alle Beträge sind im Netto enthalten.

Separat zeigt der letzte verfügbare Binance-Tiefenwert des Vortags innerhalb ±1 % für 130 von 138 Einstiegen einen medianen Anteil des Anfangsnominals an der kleineren Buchseite von 0,056 %. Extremwert KGENUSDT 19,49 %. Das misst weder die OKX-Kapazität noch die Slippage im Ausstiegszeitpunkt.

## M13.45 · Freigabe und Wiederholung

[Vorabplan #2369](https://github.com/Achi1984/meridian/issues/2369) auf #2368. Wochen nach Einstieg, 262 Wochen mit Leerwochen, zirkulärer zentrierter Vierwochen-Blockbootstrap mit 20.000 Ziehungen, Seed 1332. 93 alte und zwei neue Vergleiche. Halbierung t 2,460, Holm 0,540, Bonferroni 0,546. Gemeinsames Konto t 2,049 und beide korrigierten p-Werte 1. Erforderlich sind t über 3 und korrigierte p-Werte höchstens 0,05 sowie die weiteren Kriterien aus #2369. Gemeinsame Historie, keine neue unabhängige Stichprobe. 2027 bleibt reserviert.

Python ab 3.10, NumPy und pandas. Eingaben aus ../seven/README.md und ../risk/files.sha256 im Verzeichnis scripts/m13, Minutenarchive Tag 7 im Unterordner seven. Für dyn/ledger.csv ggf. ledger.part00 bis ledger.part06 zusammenfügen. Aus half ausführen.

    python -m unittest
    python -m unittest discover -s claude
    python replay.py
    cat ledger.part* | cmp - ledger.csv
    python excess.py
    python liquidity.py

replay.py vergleicht vier Kontrollläufe mit #2368 und alle 1.308 Abschlüsse der acht Läufe mit der unabhängigen Zahlungsrechnung aus [Claude #2370](https://github.com/Achi1984/meridian/issues/2370). Die Referenz verwendet vorgegebene Positionsgrößen und Ausstiegszeitpunkte. Sie prüft deren Zahlungsfolgen. Bei einer erzwungenen Kontoschließung bricht diese Gegenrechnung zur separaten Prüfung ab. Keine solche Sperre trat auf. Der separate Prüfer aus #2368 wurde für 1.876 frühere Abschlüsse erneut ausgeführt. Kein Betriebscode, kein Zeitplan und kein Konto geändert.
