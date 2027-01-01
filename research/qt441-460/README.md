# QT441–460 · ALGO 120 mit gemeinsamem Risikobudget

Vorab #3644. Ausführungsmodell [BTC161–170](https://github.com/Achi1984/meridian/pull/3648), 62 Termine im positiven BTC-Regime. Binance USD-M Januar bis November 2026. Nur historische Forschung, keine Kontoänderung. Keine unabhängige Vorwärtsvalidierung.

## Was bleibt bei 1.000 USDT Startkapital?

| Regel | Kelly 120 | Kelly 120/240 | Kelly 120 doppelte Kosten | Kelly 120/240 doppelte Kosten |
|---|---:|---:|---:|---:|
| Direkt |1.023,74|1.003,02|1.002,88|999,58|
| Maker |1.027,89|1.026,24|1.026,43|1.019,61|
| Immer nachkaufen |1.023,52|1.004,28|1.010,64|1.002,15|
| Adaptiv |1.027,89|1.026,24|1.026,43|1.019,61|

Die adaptive Regel löst keinen Nachkauf aus und wiederholt den Maker-Vergleich. Somit fehlt Evidenz für einen Vorteil des Wechsels. Das erste Kelly-Kapital der adaptiven 120-Minuten-Serie wird erst am 28. September eingesetzt. Elf gewichtete Geschäfte, im geteilten Portfolio sieben. Acht blockierte Termine im geteilten Modell. Der maximale Rückgang an abgeschlossenen Paketen beträgt 0,85 % bzw. 0,19 %. Offene Verluste können höher liegen. Als separate Kontrolle mit 25 % ab dem ersten Termin ergeben sich 1.063,50 bzw. 1.056,22 bei 2,19 % bzw. 1,82 % Rückgang. Die Kontrolle hat längere Kapitalbindung und ein anderes Risiko.

## Teilaufgaben

- QT441–445 validieren die eindeutigen Zeilen, übernehmen den vorher bekannten BTC-Zustand, trennen vier Ausführungsarten, halten die Kostenläufe getrennt und paaren Ausstiegszeiten desselben Signals.
- QT446–450 vergleichen 120 Minuten mit einem einzigen 50/50-Paket, verteilen ein gemeinsames Nominal, blockieren Überschneidungen bis zum letzten Ausstieg, zählen Fehlschläge und berücksichtigen nur vor dem nächsten Start vollständig abgeschlossene Pakete für die Schätzung. Das Paar hat denselben Einstieg mit zwei Verkaufszeitpunkten. Keine eigenständige ALGO-240-Strategie, keine Diversifikation über Märkte.
- QT451–455 führen auch bei Gewicht null eine hypothetische Ausführungshistorie, verlangen mindestens 30 Renditen, maximieren empirisches logarithmisches Wachstum mit Anteil zwischen null und eins, vierteln und multiplizieren mit n/(n+30). Gewicht mal kleinerem Wert aus Kapital und 1.000 ergibt das Nominal. Das Portfolio verwendet die gemeinsame Paketrendite. Keine erneute Gewichtung einzelner Teilpositionen. Die Blockierung gilt auch im Schattenlauf.
- QT456–460 vergleichen feste 25 % auf derselben Kapitalbasis, berechnen Rückgänge nach Paketabschluss, verdoppeln die Kosten und prüfen Kelly mit Claude #3645 sowie Ausführung mit Copilot #3647. Alle 992 Gewichte und alle 159 Signalprüfungen stimmen mit den Referenzen überein. Keine Freigabe. Die nächste Prüfung benötigt neue Ereignisse mit nachweisbarem Spread, realistischen Fills und tatsächlichen Wechseln.

accounts.csv enthält alle 16 Szenarien. trace.csv zeigt den Kapitalverlauf. filled zählt auch Schattenausführungen, active nur positive Kelly-Einsätze. Die Gewichte werden pro Szenario berechnet. Fehlende Ausführungen und blockierte Termine gehen nicht als Nullrenditen in die Schätzung ein.

## Reproduktion ab Branchwurzel

Python 3.11+, pandas, numpy, curl, Git und tar. Datenabruf gemäß QT161. Keine Börsenschlüssel. Die beiden Git-Objekte stammen aus #3648 und #3630.

```sh
git fetch origin pull/3648/head
git fetch origin pull/3630/head
tmp=$(mktemp -d)
git archive 7f17ab805928d2ad485e0ab7ed4d6d57140838e3 research/btc161-170 research/btc151-160 research/btc11-20 research/btc-lead | tar -x -C "$tmp"
git archive b57acb45ce2789d566a077ac46e0e58a3a105838 research/qt161-180 | tar -x -C "$tmp"
cp -R research/qt441-460 "$tmp/research/"
cd "$tmp/research/btc161-170"
python adaptive.py
python -m unittest
cd ../qt441-460
python capital.py
python -m unittest
```

Optional mit weight_ref.py aus Claude-Lauf 53182618948 im Python-Pfad prüfen über `python -c 'from capital import run; from weight_ref import weight; run(weight)'`.
