# MQ03 · Ausführbarkeit der LS11-Limits

Datenquelle [Entwurf #2167](https://github.com/Achi1984/meridian/pull/2167),
Commit 043b11c6b81606f9bbf67f2abd1a0081f26d938b,
`scripts/maker_lab/depth.json`, SHA-256
`85d040c358cd6724606b24df8a0b36e4f4d257e3245e61f682ba11e54507fdb4`.
Aus diesem Verzeichnis mit dem heruntergeladenen Archiv reproduzieren.

```sh
python execution.py /pfad/zu/depth.json
python -m unittest test_execution
```

Die 23 Signale von Oktober bis Dezember 2026 wurden jeweils mit sechs
Verzögerungen beobachtet. Die 138 Zeilen sind gepaart. Die Prüfung kontrolliert
Zeitfolge, gleiches Limit und gleiche Richtung je Signal, Reihenfolge der
Buchstufen, Kreuzung des Spreads bei Ankunft und Zeitpunkt sowie Richtung des
ersten im Archiv gemeldeten Durchhandels. Sie setzt die Vollständigkeit des
Archivs voraus. Bei einem Durchhandel lag ein späteres Geschäft jenseits des
Limits. Ob und in welcher Höhe eine eigene Order ausgeführt worden wäre,
bleibt offen.

| Latenz in ms | Post-only abgelehnt | Durchhandel | Davon Limit außerhalb der fünf sichtbaren Stufen |
| ---: | ---: | ---: | ---: |
| 100 | 16 | 7 | 2 |
| 250 | 15 | 8 | 5 |
| 500 | 13 | 10 | 8 |
| 1.000 | 11 | 12 | 9 |
| 2.000 | 12 | 11 | 9 |
| 5.000 | 15 | 8 | 8 |

Bei 41 der 56 Durchhandel-Beobachtungen fehlt bereits die sichtbare
Warteschlangengröße am Limit. Auch für die übrigen 15 fehlen vollständige,
gerichtete Einzelgeschäfte mit Mengen und ein ausführbarer Ausstiegskurs.
Daher kein historischer Nachweis für Vollausführung, Teilfüllungsquote
oder Nettogewinn. Keine Auswahl der besten Latenz.

Die Funktion `replay` ist ein separates FIFO-Szenario für ein vollständiges
Handelsband und ein bei Ankunft gültiges Buch. Mengen sind vorab in einheitliche
Basiseinheiten umzuwandeln. Sichtbares Volumen am Limit steht vor der Order.
Stornos schaffen keinen Platz. Geschäfte am Ankunftszeitpunkt zählen nicht.
Ein Durchhandel leert modellhaft die vordere Schlange, höchstens das gedruckte
Volumen füllt die Order. Der Markout zum übergebenen Ausstieg nach Slippage
enthält die Preisbewegung in beide Richtungen. Gebühren fallen nur auf
ausgeführte Mengen an. Verdecktes Volumen, eigene Marktwirkung, Funding und
zwischenzeitliche Stopps bleiben offen. Die sechs synthetischen Tests prüfen
das Modell, keine realen Fills.
