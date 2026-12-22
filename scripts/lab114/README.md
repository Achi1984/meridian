# Meridian V12.109–114 · Ursachen und Gegenprobe

[Vergleich nach Kosten](https://github.com/Achi1984/meridian/blob/v12-report114/RESULTS.md) · [Verlustrechnung](https://github.com/Achi1984/meridian/blob/v12-report114/causes.md) · [Alle Varianten](https://github.com/Achi1984/meridian/blob/v12-report114/results.csv) · [Zehn Bilder und aktueller Stand](DESK.md)

Die Auswertung verändert weder laufende Konten noch Zeitpläne. Keine Börsenaufträge, keine automatische Freigabe und kein neues Portfolio. Dieses Labor verwendet bereits mehrfach untersuchte Zeiträume. Die beiden Einzeljahre sind Stabilitätsprüfungen, keine unberührten Testdaten.

## Was wird verglichen?

- **V12.109** rekonstruiert den früheren Top-100-Verlust mit denselben Einstiegen und gleicht Nettoergebnis, Kosten, Funding und Zahl der Abschlüsse gegen V12.108 ab. Daneben wird jedes liquide Signal unabhängig in beide Richtungen mit 100 USDT bewertet. Das isoliert die Richtung von der Platzvergabe. Gleichzeitige Signale sind abhängig.
- **V12.110** verwendet das identische Umkehrsignal. Hoch mindestens 2 % über der Eröffnung vor vier Kerzen, roter Schluss mindestens 0,5 % unter dem Hoch und Volumen mindestens 1,5-mal so groß wie der Median der 96 vorherigen Kerzen. Taker zum nächsten Open. Long-Maker 0,05 % unter und Short-Maker 0,05 % über dem letzten Schluss, jeweils Durchhandel innerhalb einer Viertelstunde erforderlich. Bei sofortiger Ausführbarkeit verfällt der Auftrag. Die strengere Variante queue verlangt weitere 0,05 % Durchhandel. Das ist eine Näherung ohne historisches Orderbuch.
- **V12.111** teilt jeden monatlichen Kapitalisierungskorb am Monatsanfang nach dem von CoinMarketCap angegebenen Aufnahmedatum. Ab 365 Kalendertagen gilt ein Coin hier als älter. Das ist ein Näherungswert für Coin-Alter. Netzwerkstart, Alter des Futures und etwaige Migrationen können abweichen. Die Altersprüfung betrifft den Kapitalisierungskorb und dessen Schnittmenge mit den Umsatzrängen.
- **V12.112** nutzt [24 historische CoinMarketCap-Tabellen](cap50.json), jeweils den letzten Sonntag mit mindestens einem vollen Tag Abstand vor Monatsbeginn. Je Eintrag stehen damaliger Rang, Name als URL-Kürzel, Aufnahmedatum und Marktkapitalisierung in USD. Auswahl nach absteigender historischer Kapitalisierung aus den ersten 200 Einträgen, ohne BTC, bekannte Pegs, Goldprodukte, GRAM und nicht zuordenbare Kürzel. [Umsatz](../lab108/ranks.json) stammt ausschließlich aus dem jeweiligen Vormonat. Bei Kürzelwechseln bleiben Zuordnungsrisiken. Die Auswahl wird vor der Prüfung auf verfügbare Binance-USD-M-Kontrakte getroffen. Kein Nachbesetzen fehlender Marktdaten. [Abdeckung](https://github.com/Achi1984/meridian/blob/v12-report114/coverage.csv) nennt je Gruppe und Monat die Lücken. Monatsschlüssel in UTC-Millisekunden.
- **V12.113** vergleicht den Zeitablauf nach 32 Viertelstunden ab Auftrag (fixed), denselben Ablauf mit Stop und variabler Größe (adaptive) sowie zusätzlichen Kontogrenzen (wall). Stopdistanz entspricht zweimal der mittleren True Range der letzten 14 abgeschlossenen Kerzen, bezogen auf den letzten Schluss und begrenzt auf 1 bis 8 %. Geplantes Risiko inklusive Kosten am Stop höchstens 0,5 % des zuletzt bewerteten Kontos. Gaps zum ungünstigeren Eröffnungskurs. Ab 3 % Tagesverlust gegenüber Tagesbeginn in UTC Pause bis zum Folgetag. Ab 15 % Rückgang vom bisherigen Höchststand dauerhafte Sperre. Messung am Viertelstundenschluss, Ausstieg zum nächsten Open. Verluste können diese Grenzen überschreiten.
- **V12.114** rechnet sechs Gruppen × zwei Richtungen × drei Einstiege × drei Risikoregeln über zwei Jahre sowie zwei getrennte Einzeljahre. Zusätzlich 36 Maker-Gegenproben mit alternativem Umgang mit Lücken. Gruppen überschneiden sich und Ergebnisse dürfen nicht addiert werden.

## Kapital und Kosten

Je Variante 5.000 USDT, maximal fünf gleichzeitige Positionen zu höchstens 1.000 USDT vollständig reserviertem Nominalwert. Höheres relatives Volumen hat Vorrang. Ab 0,65 Korrelation über 96 vorherige Renditen oder bei unbestimmter Korrelation wird blockiert. Signalumsatz mindestens 100.000 USDT und mindestens 10 Mio. USDT in 24 Stunden. Auch nicht ausgeführte Limits reservieren den Platz für die laufende Kerze.

0,02 % Maker-Einstieg, 0,07 % Taker inklusive angenommener Slippage, Ausstieg immer Taker. Historische Fundingraten nach Einstieg bis einschließlich Ausstieg, Wert zum Open angenähert. Positive Werte in der CSV-Spalte funding sind gezahlte Beträge. In den Berichten steht der Ergebnisbeitrag mit umgekehrtem Vorzeichen. Stress verdoppelt Handelskosten bei denselben Positionen. Gebühren sind Modellannahmen. Keine Nachschusspflicht, Liquidationsschwellen oder Börsen-Mindestmengen modelliert. Insbesondere ungedeckelte Short-Verluste können vom tatsächlichen Margin-Verlauf abweichen.

Die V12.108-Kontrolle verwirft Fenster mit fehlenden Kursen oder Fundingterminen im geplanten Haltezeitraum rückblickend. Das ist eine bekannte Verzerrung. Die CSV-Zeilen gap prüfen stattdessen, wie sich eine Bewertung zum letzten vorhandenen Schluss bei einer später auftretenden Lücke auswirkt. Auch dieser Preis ist im Störfall nicht garantiert. Die Zeiträume 24m, first und last starten am 01.12.2024, 01.12.2024 und 01.12.2025. Die Einzeljahre werden unabhängig mit 5.000 USDT begonnen. Eine dauerhafte Sperre wird im selben Lauf nie zurückgesetzt.

## Reproduktion

Die PR-Prüfung lädt das verifizierte V12.108-Archiv aus GitHub-Lauf 50839860755 und ergänzt es um die zusätzlichen Fenster aus 50847596321. Das Ablaufdatum der Artefakte begrenzt den Zugriff. Der manuelle Workflow verwendet die gespeicherten Ranglisten und lädt die öffentlichen Binance-Archive erneut mit SHA-256-Prüfung. Spätere Änderungen beim Anbieter können Abweichungen erzeugen. Die ursprünglichen Ranglisten lassen sich mit cap114.py separat neu erheben.

```sh
export PYTHONPATH=scripts/lab114:scripts/lab108:scripts/lab102:scripts/basket96:scripts/reversal240:scripts
python3 -m unittest discover -s scripts/lab114
python3 scripts/lab114/extend114.py historical additions
cp additions/manifest.json historical/
python3 scripts/lab114/report114.py historical result
```
