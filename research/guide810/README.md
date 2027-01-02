# Guide810 · PF173 und WLD-Short

[Ergebnisse](Ergebnisse.md) · [Prüfplan #3913](https://github.com/Achi1984/meridian/issues/3913) · [Vorgänger](../guide760/README.md)

**Entscheidung** Keine Aktivierung. Die Rechenwege stimmen überein. Für einen unabhängigen Nachweis mit neuen Marktdaten und abgerechneten Kosten reicht die Datenlage nicht.

## PF181–190

PF173 reduziert im Hauptfenster den maximalen Rückgang des realisierten Saldos von 33,31 auf 20,38 USDT. In 2025 steigt er dagegen leicht von 10,14 auf 10,21. Dieses Jahr liefert 83,38 der 118,40 USDT. Ohne 2025 ergeben die übrigen beiden Einzeljahre bei dreifachen Kosten zusammen −30,51 USDT. Die Spalte 3× belastet dieselben Ausführungen. Die Zusatzdiagnose 3×Neuberechnung nutzt dreifache Kosten auch zur nächsten Größenwahl. Sie ändert das Vorzeichen der drei Jahresergebnisse gegenüber 3× nicht.

Die mix-Signale aus Guide610/660/710 bleiben fest. Start 1.000 USDT, gemeinsame Nominalgrenze 100. WLD vor SOL bei Gleichzeitigkeit. Fehlende passive Ausführungen reservieren 60 Sekunden. PF173 halbiert die Größe beim niedrigeren tatsächlich im Modell realisierten Netto der vorigen 30 vollen UTC-Tage, bei Gleichstand bleibt sie voll. DD erfasst nur abgeschlossene Geschäfte. Referenz von [Claude #3916](https://github.com/Achi1984/meridian/issues/3916) in ref.py prüft Auswahl und Größen, check_local.py unabhängig Belegung und Netto einschließlich Prüfsumme über Zeit, Coin und Größe. Alle verwenden dieselben Eingangssignale.

Hauptfenster Januar bis November je Jahr 2024–2026. Zusatzfenster 3. August bis Ende 2023 und Dezember 2024 und 2025. Dezember 2026 separat aus öffentlichen Binance-Tagesarchiven nach fehlendem Monatsarchiv. Funding-Abruf HTTP 451, daher in dec.json ausdrücklich fehlend und im Rechenlauf mit null angesetzt. Vorlauf übernimmt das bisherige 2026er Ranking, die Signalreihe startet an der Monatsgrenze neu. Neun Ausführungen, historische Zusatzprobe, kein Vorwärtstest.

## GT311–330 und LF271–290

Gleiche WLD-Neutral-Shorts vor 2026 je Börse. GT zerlegt den Ertrag, LF prüft Kosten und Gewinnkonzentration. Ohne Werte bleiben GT315, GT325, LF275 und LF285 für das erste Halbjahr 2023. Aggregationen überlappen. Das sind 50 Prüfpositionen, keine 50 unabhängigen Strategien. WLD-Short ist eine Auswahl aus beiden Richtungen, keine Neusimulation eines reinen Short-Systems.

5 Basispunkte passiv, 11 aktiv pro Seite auf den jeweiligen Umsatz, historische Funding-Komponente separat. ex3 entfernt die drei besten Trades der jeweiligen Rechnung ohne Neubelegung. Gewinnschwelle in Basispunkten je aktiver Seite bei unveränderten Ausführungen. [Copilot #3919](https://github.com/Achi1984/meridian/pull/3919) prüft in short_ref.py 344 Shorts über drei Kostensätze. Die Gesamtsumme bei dreifachen Kosten hängt auf beiden Börsen von wenigen Gewinnen ab.

## Ausführung

Erster verfügbarer OKX-Short pro Jahr. Fünf Preisstufen beim ersten Datensatz mit Empfangs- und Börsenzeit ab Sollzeit plus 0/250/1000 ms, höchstens fünf Sekunden Abweichung. Menge abgerundet unter der Annahme eines WLD pro Kontrakt wie in Guide760, historisch unbestätigt. VWAP aus sichtbaren Mengen. bp_Mitte misst die ungünstige Differenz zum zeitgleichen Mittel, bp_Einstieg zum modellierten Eröffnungskurs. 2024 kosten 1.000 ms im Beispiel 18,62 bp gegenüber dem Modellkurs inklusive Spread vor Gebühren. end ist das verbuchte Kerzenende. Die Auslösung innerhalb der Kerze ist zeitlich unbekannt. Das Buch zu end belegt daher keinen Stop- oder Zielfill. Keine Kontobelege oder individuellen Gebühren. Die 18 Messungen gehören zu drei Trades.

## Reproduktion

Im Ordner research/guide810 mit Python 3.12 ohne Netzwerk ausführen.

```sh
python -m unittest -q
python study810.py > /tmp/guide810.md
diff Ergebnisse.md /tmp/guide810.md
```

Optionaler Neuabruf über archive810.py mit Argument 0, 1, 2 für book2023.json bis book2025.json und 3 für dec.json. Die ursprünglichen Abrufe für [2023/24 und Dezember](https://github.com/Achi1984/meridian/actions/runs/53262031897) und [2025](https://github.com/Achi1984/meridian/actions/runs/53262131444) folgten Korrekturen der Archivformate und Importpfade. Keine automatischen Folgeabrufe.
