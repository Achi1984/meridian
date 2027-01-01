# WT61–90 · Vorab festgelegte Gegenprobe

[Auftrag #3743](https://github.com/Achi1984/meridian/issues/3743) und [WT60-Regeln](../wt60/METHOD.md). Zwei nach Sichtung der älteren Studie ausgewählte Kandidaten. Der Testzeitraum 01.01.2022 bis 30.11.2025 UTC überlappt nicht mit der Auswahlperiode Dezember 2025 bis November 2026. Die Daten sind im Gesamtprojekt teilweise bereits untersucht. Das ist eine historische Übertragungsprüfung, keine prospektive Validierung.

## WT61–70 · Unveränderte Auswahl

Die Funktionen candidates, settle und summary kommen direkt aus dem eingefrorenen WT60-Stand. 192 Viertelstunden Vorlauf. Die Signale nutzen nur abgeschlossene Kerzen. Für ALGO gilt regime_plain. Nach dem BTC-bestätigten Ausbruch mit erhöhtem Volumen muss der Schluss binnen vier Kerzen zurück in die ursprüngliche Spanne. Einstieg gegen den Ausbruch bei passendem BTC-Trend über 24 h, fallendem Open Interest über eine Stunde und Funding zulasten der Ausbruchsseite. OI liegt um einen Balken zurück. Bei fehlenden Filterdaten keine Zulassung.

Für SOL gilt burst_follow. Mindestens drei unterschiedliche Ereignissekunden derselben Zwangsseite im halboffenen 60-Sekunden-Fenster innerhalb einer 15-Minuten-Kerze. Ereignis und Empfang im selben Balken. Beide Richtungen gleichzeitig schließen ein Signal aus. Zwangskäufe führen zu Long, Zwangsverkäufe zu Short. Nur direkte Tardis-Meldungen an den Monatsersten. Fehlende Tage liefern keine Signale, werden aber für die Bewertung bereits laufender Positionen mit den vollständigen Binance-Kerzen berücksichtigt. Die Ergebnisse sind kein Modell für eine tägliche Kaskadenstrategie.

Binance-USD-M-Monatsarchive mit SHA-256-Abgleich. Fehlende Kerzen aus Tagesarchiven des identischen Kontrakts und Intervalls, vorhandene Überschneidungen müssen übereinstimmen. Keine Interpolation. Nullumsatz ist nur bei identischen OHLC und null Taker-Käufen als Referenz zulässig. Enthält eine WT90-Position einen solchen Balken oder eine fehlende Finanzierung, bleibt ihre Zeit belegt und die Abrechnung entfällt. BTC ist nur Referenz.

## WT71–85 · Vergleich und Belastung

[ALGO 120/240](bench.md) wird mit identischem Nominalbetrag und zusätzlich zum Abgleich mit voller Größe simuliert. Kein Stop in den beiden Zeitreferenzen. Die gleichen Nominalbeträge bedeuten daher kein identisches Verlustrisiko.

Einzelkonten und gemeinsames Konto starten jeweils mit 150 USDT. Das gemeinsame Konto nimmt gleichzeitig nur eine Position an, bei zeitgleichem Eingang zuerst ALGO. Die nächste Belegung ist ab dem Balken nach Schließung möglich. 1 % Stoprisiko vor Kosten, 1,5 % Stop und 2,5 % Ziel. Stop zuerst bei Doppelberührung, Eröffnung bei Stoplücken. Funding nach Einstieg bis einschließlich Beginn des Ausstiegsbalkens, Open statt Markpreis als Näherung. Modellkosten 5 bp Gebühr und 2 bp Slippage auf beide Umsätze. Keine Buchsimulation oder Mindestgrößen.

- results.csv enthält durchgehende Konten und separat gestartete Kalenderjahre. period 2025 endet im November. signals zählt alle Kandidaten, blocked belegte Zeiten inklusive Kollisionen, missing nicht abgerechnete Trades. dd ist der maximale Rückgang zwischen abgeschlossenen Positionen in Prozent. stress verdoppelt die Kosten auf 14 bp je Seite. minus3 lässt die drei besten UTC-Einstiegstage jedes Laufs ohne Nachbesetzung weg. max_streak zählt aufeinanderfolgende negative Abschlüsse, loss_pct den größten zusammengesetzten Serienverlust, der auch bei einer kürzeren Serie auftreten kann.
- btc.csv rechnet die vorhandenen Abschlüsse mit positivem, neutralem oder negativem BTC-Verlauf über 24 Stunden separat ab jeweils 150 nach. Keine Nachbesetzung oder Auswahl eines neuen Filters. Die Zeitabschnitte sind nicht addierbar.
- replay.json enthält pro Konto und Abschluss Markt, Einstieg und Ausstieg als Index ab 30.12.2021 00:00 UTC, Richtung, Preise, Fundingpaare, Nettorendite, Stressrendite, BTC-Vorzeichen und Ausstiegsgrund. Die gemeinsamen Trades wiederholen zum Teil Einzelkonten und zählen nicht als zusätzliche Evidenz.

## WT86–90 · Reproduktion

Python ab 3.11 im Ordner research/wt90 mit den benachbarten WT-Ordnern und scripts/basket96 und scripts/lab102. validate.py benötigt Zugriff auf die genannten Archive. sources.json enthält die Prüfsummen und Datenlücken des jeweiligen Abrufs. audit.py benötigt zusätzlich die zwei im Bericht verlinkten Referenzmodule im Python-Suchpfad.

    python -m unittest discover
    python validate.py
    python audit.py

Keine Kalibrierung, keine nachträgliche Kombination von Filtern und keine Freigabe. Die Ausgabe des Referenzvergleichs steht im Laufprotokoll unter BENCH90.
