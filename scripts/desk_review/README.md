# Meridian · Prüfung vor einem simulierten Einstieg

Der Prüflauf zu #3160 ist unabhängig vom Handel. Er hat keinen Orderpfad, holt keine laufenden Preise und verändert weder die App noch V12. Der PR-Check nimmt eine feste öffentliche Paperdatei aus dd4bc703 und prüft ihre Identität vor der Nachrechnung. Die zwei Einträge in review.json sind eine begrenzte Übersicht, kein vollständiges Versuchsregister. Synthetische Fälle und Beobachtungen aus dem Betrieb können keine Strategie freigeben. Die separate iOS-Auswertung steht in #3157.

## Reproduktion ab Repository-Wurzel

```sh
export PYTHONPATH=scripts/v12
python3 -B -m unittest discover -s scripts/v12 -p test_risk.py
python3 -B -m unittest discover -s scripts/desk_review
python3 -B scripts/desk_review/check.py
```

Optional mit `--btc DATEI` den [eingefrorenen Vergleich](https://github.com/Achi1984/meridian/blob/dd4bc703fadce32cab239dc91b1f069a32ea2d3f/btc-compound-paper.json) nachrechnen. Nur dieses Archiv ist zugelassen. Bei den acht Paaren stammt die Kontrollseite aus dem Primärjournal, die Alternative aus den einzelnen Ausstiegen. Das Verfahren prüft die bereits gespeicherten Befunde aus #3157. Keine neuen Forschungseingaben.

## Annahmen

- Nur lineare Beispiele in einer Kontowährung. Ask für Long und Bid für Short. Der Planverlust umfasst Stoppdistanz, Kosten beider Seiten und einen angenommenen zusätzlichen Verlust je Einheit. Abrundung auf Mengenschritte. Der Kapitaldeckel begrenzt den einzelnen Einstieg einschließlich Einstiegskosten auf das Eigenkapital.
- Bei 10.000 USDT, 44.000 Einstieg, 41.000 Stopp, 10 Basispunkten je Seite und 20 USDT zusätzlichem Puffer je BTC entstehen 3.105 USDT Planverlust je BTC. Der nächste Mengenschritt oberhalb 0,0161 BTC wäre mit 50,301 USDT bereits zu groß.
- Hypothetische Zusatzgrenzen für den Vergleich. Ab 5 % Rückgang gilt 0,25 % statt 0,5 % pro Einstieg. Ab 10 % Rückgang oder 2 % Tagesverlust wird gesperrt. Die bestehenden V12-Prüfungen für Woche, Gruppe und Gesamtbudget gelten zusätzlich. Bestehende Konten behalten ihre bisherigen Regeln.
- Testwerte für Datenqualität sind Kursalter ab fünf Sekunden, Lebenszeichen ab zwei Stunden, Spread ab fünffachem Vergleichswert, Menge ab dreifacher Normalmenge. Referenzwerte sind Eingaben. Die Größenprüfung ist keine technische Brokersperre.
- Die Beispiele setzen korrekte, zeitgleiche Eingangswerte inklusive reservierter Risiken voraus. Es gibt keine gemeinsame Reservierung, keinen persistenten Notstopp und keine Wiederanlaufberechtigung. Tatsächliche Kurslücken können den Puffer übersteigen. Ein Ergebnis model_only ist ausschließlich eine Modellrechnung.

## Arbeitsablauf

Eine Quelle pro Eintrag, höchstens fünf je Bericht. Regel, Befund, offene Evidenz und Entscheidung festhalten. Nur zurückstellen oder verwerfen. Ein neuer Versuch benötigt einen eigenen dokumentierten Plan einschließlich aller Varianten. Die laufende Überwachung und der rollierende Holdout-Vertrag bleiben getrennt. Bestehende Nachtaufträge bleiben unverändert.
