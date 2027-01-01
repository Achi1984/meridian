# WT91–120 · Methodik und Grenzen

[Vorabplan](PLAN.md) · [Auftrag](https://github.com/Achi1984/meridian/issues/3760) · [WT60](../wt60/METHOD.md). Vorab festgelegt waren SOL, der Übertragungsmarkt ALGO und die gemeinsame Rechnung. Alle Varianten sind in results.csv enthalten. Die gleiche Historie ist teilweise bereits in WT60 und WT90 untersucht worden. Schwellen wurden in dieser Studie nicht nachträglich angepasst. Die Ausführungszerlegung im zweiten Lauf war eine nachträgliche Diagnose.

## WT91–100 · Was als Erschöpfung zählt

Zeitstempel sind UTC-Kerzenanfänge. Eine 15-Minuten-Kerze k enthält eine Kaskade, wenn mindestens drei unterschiedliche Ereignissekunden einer Zwangsseite im selben halboffenen rollenden 60-Sekunden-Intervall liegen. Ereignis und Empfang müssen im gleichen Viertelstundenbalken liegen. Bei Kaskaden beider Seiten zählt der Balken nicht. d ist +1 für erzwungene Käufe und −1 für Verkäufe. Es sind gemeldete Ereignisse, keine vollständige Aufzeichnung aller Zwangsliquidationen.

| Kürzel | Zulassung |
|---|---|
| base | Alle Kaskaden mit positivem Handelsvolumen in k und k+1 |
| oi | Zusätzlich Open Interest am Beginn von k+1 strikt unter dem Wert am Beginn von k |
| fade | Zusätzlich zu base ist der Druck in k positiv und in k+1 strikt kleiner |
| primary | Sowohl oi als auch fade |

Der Druck ist d × (2 × aggressives Kaufvolumen / Gesamtvolumen − 1). Er misst den Anteil aggressiver Käufer bzw. Verkäufer in Richtung der Kaskade. Ein Wechsel der dominierenden Seite ist zulässig. Aussagen über die Tiefe des Orderbuchs oder absolute Auftragsmengen sind damit nicht möglich. Alle aktiven Einstiege erfolgen erst am Open k+2. Der neueste OI-Wert ist dann einen Balken alt. Die Vergleichsgruppe base handelt deshalb später und in die andere Richtung als die ursprüngliche SOL-Strategie aus WT90.

## WT101–110 · Zwei getrennte Zusatzbedingungen

- relative erfordert für die Gegenrichtung eine passende 24-Stunden-Rendite relativ zum arithmetischen Mittel von BTC und ETH. Vergleich der Schlusskurse von k+1 und k−95. Outperformance für Long, Underperformance für Short.
- funding nutzt ausschließlich die letzte Abrechnung vor Einstieg. Bei Zwangsverkäufen muss der Satz positiv, bei Zwangskäufen negativ sein. Der Absolutbetrag muss mindestens dem 81. aufsteigenden Wert der 90 vorigen absoluten Sätze entsprechen. Die jeweils geprüfte Rate ist aus dieser Referenz ausgeschlossen. Fehlende Termine sperren die Bedingung. Die 177 älteren Raten je Markt vor dem Anfang der Kursreihe dienen nur dem Vorlauf.

Beide Bedingungen sind getrennte Ergänzungen zu primary. Es gibt keine nachträgliche Kombination.

## WT111–115 · Ausführung

Start mit 150 USDT je Rechnung, Positionsnominal zwei Drittel des Guthabens. 1,5 % Stop entspricht vor Kosten 1 % Stoprisiko. Ziel 2,5 %. Bei konkurrierenden Treffern wird zuerst der Stop angenommen. Kurslücken durch den Stop zählen zum schlechteren Open. Positive Fundingraten belasten Longs. Verwendet wird der Kurs am Beginn des Abrechnungsbalkens als Markpreis-Näherung nach dem Einstieg bis zum Ausstieg einschließlich. Letzter Periodenschluss als Endbewertung. Nullumsatz während der Position oder fehlende Abrechnung führt zum Ausschluss unter Beibehaltung der belegten Zeit.

- active handelt gegen die Kaskade, follow in ihrer Richtung. Je 7 Basispunkte auf den jeweiligen Ein- und Ausstiegsumsatz einschließlich modellierter Slippage.
- limit handelt gegen die Kaskade mit einer nur für k+2 gültigen Limitorder zum Schluss von k+1. Ein Kauf muss unter dem Open liegen und vom Tief strikt unterschritten werden. Für Verkäufe gilt das Umgekehrte. Keine Zielausführung im Füllbalken, der Stop bleibt aktiv. 2 Basispunkte Einstieg und 7 Ausstieg. Die angenommene Ausführung ist keine belegte Maker-Füllung. Warteschlange, Latenz, Mindestgrößen und Teilfüllungen fehlen.
- Bei normaler Nachbelegung darf ab dem nächsten Balken nach Schließung oder Ablauf einer Order erneut gehandelt werden. Verzögerungen und ungefüllte Orders verändern dadurch die Menge späterer Gelegenheiten. Die Zeilen pair_follow und pair_limit sperren beide Seiten bis zum späteren Exit. Sie vergleichen die gleichen Zeitpunkte und schließen bei einer Datenlücke beide Seiten aus. Bei einem nicht gefüllten Limit bleibt das Konto für diesen Versuch unverändert.

## WT116–120 · Auswertung

SOL und ALGO werden separat sowie zusammen mit höchstens einer offenen Position und SOL-Vorrang bei Gleichzeitigkeit simuliert. all läuft durchgehend von Januar 2022 bis November 2026. Die Kalenderjahre starten jeweils neu. 2026 endet im November. Nur die jeweiligen Monatsersten liefern Liquidationsmeldungen, nachfolgende Kerzen werden zum Bestätigen und für Ausstiege verwendet. Inaktive Tage ohne Meldedaten sind keine beobachteten Tage ohne Kaskaden.

Die 216 Zeilen enthalten drei Konten, sechs Zeiträume und zwölf Varianten bzw. Paaransichten. Die Zeilen sind voneinander abhängig. candidates zählt Signale vor Belegung, blocked bereits belegte, excluded nicht auswertbare Versuche, misses ungefüllte Limits und trades abgerechnete Positionen. dd_pct ist der maximale Rückgang zwischen abgeschlossenen Positionen. stress verdoppelt beide Kostensätze. minus3 entfernt im Rückblick die drei besten UTC-Einstiegstage gemessen an zusammengesetzter Rendite ohne Nachbesetzung. Bei bis zu drei aktiven Tagen ist der Wert nicht aussagekräftig. Ein Endstand von 150 bei null Trades ist kein Gewinnnachweis.

## Reproduktion

Python 3.11+ aus research/wt120 mit den benachbarten WT-Ordnern und scripts/basket96 sowie scripts/lab102. Die Abrufe benötigen Netzwerkzugriff. Die jeweiligen source-Prüfsummen stehen nach Abruf in sources.json. references.py benötigt pressure_ref.py und passive_ref.py aus den im Bericht verlinkten Ständen auf dem Python-Suchpfad.

    python study120.py
    python diagnostic.py
    python attribution.py
    python uncertainty.py
    python references.py
    python -m unittest discover

inputs.json enthält die zur Gegenprüfung benötigten Kaskadenmerkmale pro Ereignisbalken. Spalten sind Markt, Einstiegsindex ab 30.12.2021, Zwangsrichtung, Volumen und Taker-Käufe beider Kerzen, beide OI-Messpunkte, OI- und Druckflag, Limitpreis, Open, Hoch, Tief und modellierte Füllung. pairs.json umfasst die gemeinsamen Versuche samt abgerechneten Nettorenditen. Die Roharchive werden nicht im Projekt dupliziert.

Die zusätzlichen Skripte attribution.py und uncertainty.py erzeugen aus pairs.json die Aufteilung nach Füllung und den monatlichen Wiederholungsvergleich. Monatsblöcke enthalten alle realisierten Renditen der paarweisen Versuche nach Einstiegsmonat. Ein ungefülltes Limit trägt null bei. Der fehlende ALGO-Monat August 2024 bleibt ausgeschlossen. 10.000 Ziehungen mit festem Startwert 3760, jeweils so viele Monate wie beobachtet. Die 250. und 9.750. sortierte Differenz sind als Orientierung ausgewiesen. Diese Diagnose war kein Auswahlkriterium.
