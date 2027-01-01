# WT121–150 · Prüfaufbau

[Vorabplan](PLAN.md) · [Auftrag](https://github.com/Achi1984/meridian/issues/3770) · [Regeln WT120](../wt120/METHOD.md). Forschung mit derselben Auswahlhistorie und festem Signal. Keine nachträgliche Schwellenwahl. Alle Zeitangaben UTC.

## WT121–125 · Reichweite

Tardis liefert öffentliche Tagesstichproben zu Monatsersten. Für SOL und ALGO werden zwölf zusätzliche Monatserste 2021 und der 1. Dezember 2026 geprüft. Die ursprüngliche Historie für Renditen bleibt Januar 2022 bis November 2026. Nur Ereignisse mit identischem 15-Minuten-Balken für Börsen- und Empfangszeit zählen. Es gelten weiterhin drei verschiedene Ereignissekunden derselben Zwangsseite im halboffenen 60-Sekunden-Intervall. Gegenläufige Kaskaden im selben Balken bleiben außen vor.

extra.csv nennt die Zahl der Meldungen und Kaskaden, vorhandene OI- und Taker-Paare und die daraus prüfbaren Signale. Leere Felder bedeuten unbekannt. Die zweite Abdeckungsprüfung nimmt bei fehlenden Binance-Metriken den letzten verfügbaren Tardis-Derivate-Ticker bis zur jeweiligen Viertelstundengrenze mit maximal 60 Sekunden Abstand. Maßgeblich ist der spätere von Börsen- und Empfangszeitpunkt. Die Grenze bezieht sich auf den Ticker. Der darin fortgeschriebene OI-Wert kann älter sein. Diese Diagnose wird nicht in die erste Reihe oder die Rendite gemischt.

## WT126–135 · Rekonstruktion des ALGO-Einstiegs

Die eingefrorenen WT120-Eingaben werden vor dem Lauf per SHA-256 abgeglichen. In allen 90 Kandidatenbalken werden die einzelnen Transaktionen von Binance USD-M aus geprüften Tages-ZIPs gelesen. Chronologie, Datum und alle vier OHLC-Preise werden geprüft. Die gespeicherten Signale erfordern OI-Rückgang im Kaskadenbalken und nachlassenden signierten Taker-Druck im Folgebalken. Ab dessen Schluss ist das Limit bekannt. ALGO handelt gegen die Kaskade.

- base bezeichnet hier das bisherige WT120-Limit. Die Gegenprobe ab Millisekunde 0 nutzt den ersten Handelspreis und strikten Durchhandel mit passender Taker-Seite. zero_ms in orders.csv zeigt die erste qualifizierte Meldung in Millisekunden ab dem Balkenbeginn.
- tape wartet eine Sekunde. Für einen Kauf muss der erste beobachtete Preis ab 1.000 ms strikt über dem Limit liegen. Der erste niedrigere Preis als das Limit mit passivem Käufer zählt als Modellfüllung. Für einen Verkauf gilt das Spiegelbild. Endgrenze 900.000 ms exklusiv. Der erste spätere Trade ist eine Näherung für Marktgängigkeit. Er kann deutlich später kommen als die geplante Platzierung. Dies ist ein getrenntes Latenzmodell, keine sichere Untergrenze der Ausführungen.
- Die Stopprüfung im Füllbalken berücksichtigt erst den qualifizierten Trade und spätere Preise. Kein Gewinnziel im Füllbalken. Die ursprüngliche WT120-Ausführung übernimmt alle weiteren Balken. Das Modell unterstellt eine vollständige Füllung zum Limit und kennt weder eigene Queue-Position noch tatsächliche Latenz, Teilausführungen oder Ablehnungen.
- Nachträgliche Plausibilitätskontrolle mit Tardis-Geld- und Briefkursen. Der letzte beobachtete Quote höchstens eine Sekunde vor dem geplanten Platzierungszeitpunkt muss für ein ruhendes Kauflimit einen höheren Briefkurs zeigen, für ein Verkaufslimit einen niedrigeren Geldkurs. Später eingegangene Informationen werden nicht rückdatiert. Fehlende Quotes sind unbekannt. Die Ergebnisse ändern den festgelegten Test nicht.

## WT136–145 · SOL, Risiko und Belegung

SOL handelt wie primary_follow in Richtung der Kaskade. Alle 701 Kandidaten und alle 90 ALGO-Kandidaten vor Positionssperren werden bewertet. Pro Reihe maximal eine Position, Folgesignal frühestens im nächsten Balken nach Schließung. Alle Konten starten mit 150 USDT. Nominal zwei Drittel des aktuellen Guthabens, 1,5 % Stop und 2,5 % Ziel. Stop zuerst bei konkurrierenden Treffern. Funding einschließlich Beginn des Ausstiegsbalkens, ohne Einstiegszeitpunkt, Open als Näherung. 7 Basispunkte je aktive Seite und 2 für passiven Einstieg. stress verdoppelt beides. Nullumsatz während einer Position oder fehlende Abrechnung sperrt die Zeit und schließt den Ertrag aus.

Die BTC-Richtung vergleicht den letzten abgeschlossenen BTC-Schluss mit dem Schluss 24 Stunden davor. Jahres- und BTC-Zerlegungen verwenden nur die schon ausgewählten Trades. Kein Nachbesetzen und kein Handelssignal aus der nachträglichen Auswahl. omit entfernt die Positionen des jeweiligen Einstiegsjahres. minus3 entfernt rückblickend die drei besten UTC-Einstiegstage. Diese Rechnungen sind Diagnosen auf demselben Pfad.

paired wartet für den Vergleich der aktiven und der verzögerten passiven ALGO-Ausführung bis beide Seiten frei sind. filled und not_filled berechnen die aktiven Abschlüsse für diese Teilmengen ab jeweils 150. Die Endstände der Teilmengen sind nicht additiv. bars zählt alle von der Position berührten Viertelstunden einschließlich Ein- und Ausstieg. hours ist die entsprechende Rasterdauer, keine sekundengenaue Messung. Ungefüllte Orders zählen nicht als offene Position. Es gibt keine Annahme über vom Handelsplatz reservierte Margin.

## WT146–150 · Reproduktion

Python 3.11+ aus research/wt150 im Meridian-Repository. Internetzugriff für Abrufe erforderlich. Tagesdaten und Quellprüfsummen werden mit den jeweiligen Läufen erzeugt. extra.csv und ticker.csv entsprechen den EXTRA150- und ALT150-Protokollzeilen. audit150.py benötigt die beiden im Bericht verlinkten, überprüften Referenzmodule im Python-Suchpfad.

    python extra.py
    python run150.py
    python report150.py
    python supplemental.py
    python audit150.py
    python -m unittest discover

ledger.json verwendet Viertelstundenindizes ab 30.12.2021. Je Variante sind letzter belegter Balken, Status, Kontorendite und Stressrendite gespeichert. evidence enthält ab einer Sekunde den jeweils ersten Trade je Kombination aus Limitrelation und Maker-Seite. Diese Reduktion bewahrt den ersten Preis und die erste qualifizierte Ausführung. Die Gegenprüfung bezieht sich auf diese Ereignisse. Eine vollständige Wiederholung liest alle Tagesarchive neu.
