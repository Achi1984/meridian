# WS01–20 · isolierte Forschung

Vorabplan in #2892. Keine Orders, Kontoänderungen, Zeitpläne oder Auswahl eines Siegers. Die Daten enden vor 2027 UTC. Python 3.12 im Repository-Stamm. Die Rohdaten bleiben in v12-data. Für den dokumentierten Versuch das Verzeichnis output aus Commit 49cfce29e38ec6d065f2b9da17563db8116621ec separat bereitstellen. Benötigt werden report.json, trades.json und history.json. Codebasis 7c1b2280.

```sh
python -m pip install -r research/ws20/requirements.txt
python -m unittest discover -s research/ws20
python -m research.ws20.replay /path/to/output
python -m research.ws20.study /path/to/output --vintages vintages.csv
```

## WS01–05 und WS20

results.txt zeigt Dezimalrenditen und positive maximale Tagesendverluste vom letzten Hoch. Start 1.000 USD pro Variante. 28.10.–08.12.2026, nur die ersten 42 Entwicklungstage der 60 Tage, davon 14 Tage Cash. Die vier alten täglichen Bruttoreihen vor Umschichtungskosten stimmen mit dem Archiv bei beiden Kostenniveaus auf 1e-12 überein. LS07 und LS08 werden mit offenen Positionen täglich neu bewertet, LS21 kommt aus dem Archiv. Die Botrenditen enthalten modellierte Kosten. Doppelter Stress verwendet quant_stress und verdoppelt die Transferkosten. Funding bleibt historisch.

portfolio.compare erwartet vollständige tägliche Netto-Dezimalrenditen je Bot mit UTC-Mitternacht als Tagesbeginn. correlations zeigt bis zu 60 gemeinsame Tage. WS03 verwendet gleiches CVaR95-Risikobudget und die LS23-Skalierung auf höchstens 1 % historische Tagesverlusterwartung im schlechtesten 5-%-Bereich. Das gilt für Zielgewichte vor Ausführung. Bei konstanten Reihen oder fehlgeschlagener Schätzung gilt Cash als Ziel, mit denselben Kapazitätsgrenzen. Pro Basisszenario scheiterte ein Fit. Zwei Warnungen zu möglicher numerischer Ungenauigkeit im Gesamtlauf. Keine Nachoptimierung. Bei so wenigen Tagen basiert die Schätzung auf sehr wenigen Extremwerten.

Verkäufe vor Käufen, Änderung je Bot bis 25 % des NAV pro Tag, Gebühren von 10 oder 20 Basispunkten auf absolute Transfers, Gewichtsdrift und unverzinste Liquidität. Modellannahmen, keine gemessenen Ausführungskosten oder Orderbuchlimits. bt bucht die gleichen Trades als Bruchteile nach und vergleicht den täglichen Kontowert. Es kontrolliert die Buchhaltung, nicht die Signalbildung.

LS23 und Equal identisch. Bei doppelten Kosten verlieren alle. ex5 entfernt den Dollarertrag der fünf besten abgeschlossenen Quelltrades am Ausstiegstag, hält weitere Quelltrades fest und berechnet die Allokation neu. Das ist eine Sensitivität ohne Neusimulation der Quellorders. ex5weeks streicht fünf beste ISO-Wochen inklusive Randwochen. Es bleiben nur zwei Teilwochen bzw. Wochen. Kein belastbarer Robustheitsnachweis. Keine operative Freigabe.

## WS06–10

Alternativ zum CSV kann study mit --fred und FRED_API_KEY in der Umgebung historische Veröffentlichungsstände über die FRED-API abrufen. Schema und Fristen in macro.py. Eine Revision zählt frühestens am nächsten UTC-Tag. Liquidität aus WALCL und M2SL, Stress aus VIX und Hochzinsaufschlag. Negativer Gesamtscore halbiert Zielgewichte. Fehlende Komponenten sperren den Vergleich. Vorwärtsfenster überlappen, für 60 Tage reicht dieses Archiv nicht. Tests mit künstlichen Revisionen, kein echter Makroabruf.

## WS11–19

events.py enthält die Schnittstellen mit Spaltenschemata. finbert benötigt optional torch, transformers und ein lokales ProsusAI-Modell im Safetensors-Format. signals verknüpft normalisierte Osiris-Ereignisse mit archivierten Nachrichten und Minutenkursen. scan verarbeitet historische Aktienkurse, Form 4, EPS und 13F mit damaligem Veröffentlichungsstand. outcomes liefert getrennte Ergebnisse für 5, 10, 20 und 60 Sitzungen. Fehlende Ausstiege bleiben offen. Datenimporte aus Live-Konten und Modellgewichte sind nicht enthalten. Bisher nur synthetische Signal- und Scannertests, keine Aussage zum Ertrag dieser Filter.
