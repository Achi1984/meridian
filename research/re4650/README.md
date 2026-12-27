# RE46–50 · Warum die Ausbrüche verlieren und was ein Short bringt

**Beide Handelsideen verwerfen.** Long reicht die Bruttobewegung in keinem Zeitraum für die modellierten Kosten. Die Umkehr nach einem Fehlausbruch ist zu selten und im späteren Zeitraum von wenigen Gewinnen abhängig. Kein Eingriff in Bots oder M19. [Festlegung](PLAN.md) im Commit 13618a9 auf #2794 vor Messung. [Quellen des Ausgangstests](../re4145/README.md).

Jeder Zeitraum beginnt separat mit 1.000 USDT, sechs eigenständigen Anteilen und Wiederanlage je Coin. BTC, ETH, ADA, DOGE, SOL und XRP. Früh 29.01.2022 bis 31.12.2023, spät 29.01.2024 bis 30.11.2026 UTC. Keine Kurse ab Dezember 2026. Zahlen in USDT. 7 bp je Seite inklusive angenommener Slippage, doppelt 14 bp. Keine tatsächlich abgerechneten Kontogebühren. Simulation ohne Prüfung der Markttiefe, Mindestorder oder individuellen Marginregeln.

## RE46 · Die 3.135 ursprünglichen Spot-Einstiege

[Verlustzerlegung](losses.csv). Signale und Ergebnisse je Coin stimmen mit #2794 überein. Spotmessung auf den tatsächlichen simulierten Mengen. Kein eigenständiger Test eines kürzeren Ausstiegs.

| Zeitraum | Verlusttrades | Davon brutto negativ | Erst nach Kosten negativ | Erste 30 min brutto | Zweite 30 min brutto | Kosten | Netto |
|---|---:|---:|---:|---:|---:|---:|---:|
| Früh | 775 | 718 | 57 | +171,74 | −59,77 | 315,43 | −203,46 |
| Spät | 971 | 892 | 79 | +112,67 | −25,88 | 339,99 | −253,20 |

Viele Verlierer und trotzdem positiver Bruttobeitrag sind vereinbar, weil auch die Größen der Gewinne zählen. Die erste halbe Stunde allein deckt bei diesen Größen die gesamten Hin- und Rückkosten ebenfalls nicht. Vom letzten Signalschluss bis zum 15 Minuten späteren Kauf lag die mittlere Preisänderung bei −1,53 bzw. +2,01 bp. Das ist eine Veränderung vor Einstieg, kein realisierter Ertrag.

## RE47–48 · Was beim Signal bekannt war

[Gruppen](failure.csv). Tief vor Hoch unter fünf Schlusskursen mit mehr als 3 % Spanne. Letzter Schluss höchstens in der Mitte zwischen Tief und Hoch ergibt 26 bzw. 30 Fehlausbrüche. Das ist eine vorab definierte Rücklaufregel. Ein späterer Verlust bestimmt die Zuordnung nicht. Kein zusätzlicher Bestätigungszeitraum.

[Umsatz und Beschleunigung](activity.csv). Keine der vier Gruppen trägt in beiden Zeiträumen positiv bei. Bei höherem USDT-Umsatz als im Mittel der vier vorhergehenden Viertelstunden und steigender Viertelstundenrendite lagen die Beiträge bei −45,37 und −100,33. Das sind Anteile des Originalkontos, keine getrennt kapitalisierten Konten. Keine nachträgliche Filterwahl.

## RE49 · Short auf Binance USD-M

Gleiche Spot-Signalzeitpunkte für alle Vergleiche. Short nach 15 Minuten zum Perp-Open, Rückkauf nach 60 Minuten. Keine Hebelverstärkung. Nur 56 Fehlausbrüche unter 3.135 Signalen. Die niedrigere Handelsfrequenz erklärt einen Teil des kleineren absoluten Verlusts gegenüber den Kontrollen. [Einzelabrechnungen einschließlich Stress](failed.csv).

| Zeitraum | Anzahl | Brutto | Kosten | Funding | Netto | Alle Signale short | Nur gehaltene Ausbrüche short |
|---|---:|---:|---:|---:|---:|---:|---:|
| Früh | 26 | −17,75 | 5,98 | −0,07 | −23,80 | −372,89 | −363,31 |
| Spät | 30 | +9,15 | 6,94 | +0,18 | +2,39 | −436,58 | −437,55 |

Die Short-Abrechnung nutzt 32.385 archivierte Fundingtermine mit ihrem tatsächlichen Zeitstempel über die sechs vollständigen Datenreihen. Auf die 56 Positionen entfallen nur vier bzw. zwei Zahlungen. Positive Rate ist eine Gutschrift. Nominal zum Markpreis-Open des zugehörigen 15-Minuten-Intervalls als Näherung des Abrechnungspreises. 25 ergänzende Tagesarchive für Markpreise und zehn für SOL- und XRP-Perpetuals. Kein Ersatz durch Perp-Open erforderlich. [Archivprüfsummen](manifest.csv). SOL wechselte im November 2022 von acht auf vier und zwei Stunden. Am 10.11. um 04 Uhr ist ein 2h-Intervall nach vier Stunden Abstand ausgewiesen. Es gibt keinen 02-Uhr-Eintrag im Archiv. Keine Rate ergänzt. Keiner der 56 Fehlausbruch-Shorts überlappt diesen Zeitpunkt. Für die Kontrollgruppen bleibt dort eine Unsicherheit am Ausstieg bzw. im Verzögerungsstress.

## RE50 · Belastung und Abgleich

[126 Auswertungen](scores.csv), davon 18 Körbe mit jeweils sechs Einzelkonten. Netto nach doppelten Kosten bei 15 Minuten Wartezeit −29,65 und −4,57. Bei 60 Minuten Wartezeit und doppelten Kosten −29,53 und +2,53. Bei normalen Kosten Drawdown 3,04 und 2,96 % aus Viertelstundenschlüssen und realisierten Ergebnissen. Ohne die fünf besten positiven Trades −40,34 und −40,16. Ohne die fünf stärksten positiven Verkaufswochen −34,42 und −34,14. Beiträge separat bei festen Beträgen entfernt. Bei ungünstiger Zuordnung von Funding innerhalb einer Minute um Einstieg und Ausstieg nur Belastungen angesetzt und Konten neu aufgezinst. Dann −23,95 und +2,39. Frühe Stichprobe bereits unter der Mindestzahl von 30. Kein unabhängiger Zukunftstest.

[Claude #2796](https://github.com/Achi1984/meridian/issues/2796), [GitHub-Lauf](https://github.com/Achi1984/meridian/actions/runs/52068269741), Artefakt 17958663755. shortref.py prüft die Rechnung mit denselben Eingabedaten bei allen 18.810 simulierten Abschlüssen einschließlich Kontrollen und Kostenwiederholungen. Keine Abweichung über 1e-8 USDT. Kein unabhängiger Datenbezug. GitHub lehnte die Copilot-Zuweisung #2797 mit 403 ab. Lokale Tests prüfen zusätzlich das Kostenmodell und die Wochenberechnung.

## Reproduktion

Im Verzeichnis research/re4650 mit Python 3.12, pandas 2.2, NumPy und curl in dieser Reihenfolge ausführen.

```sh
python prepare.py
python shorts.py
python -m unittest -q
```

Die Programme verwenden geprüfte Cachedateien oder laden begrenzte Monats- und Tagesarchive von data.binance.vision. Die Spot-Referenzdateien aus ../re4145 sind erforderlich. Die vollständigen Journale events.csv und journal.csv entstehen lokal. SHA-256 im geprüften Lauf 36925d5d1d5c053911a5a51a7f8ff3ec3b9c2e270940ea0d22afa6f5180e3b5 und aa7eff88c3b53244569f1ee70886481ed5ead6d0f91f7900be599203e3cd7c4c.
