# BTC02–10 · Kommt der Altcoin erst nach dem BTC-Ausbruch?

[Vorabregeln #3509](https://github.com/Achi1984/meridian/issues/3509) · [BTC01](../btc-lead/README.md) · 2025 als separates Kalenderjahr nach 2024. Frühere Meridian-Analysen können diesen Zeitraum bereits verwendet haben. Die Wahl der sechs Kontrakte wurde durch BTC01 beeinflusst. Kein unabhängiger Nachweis für eine neue Handelsregel.

**Ergebnis** · Alle 27 Kombinationen aus Beobachtungszeit, Korb und Hebel verlieren bei gemeinsamer Betrachtung von Long und Short. Basiskosten ergeben −5,12 bis −1,21 %, Stresskosten −5,94 bis −1,46 %. Die Vergleiche verwenden dieselben 37 Signale. Keine Aktivierung.

## BTC02–04 · Vorlauf

[229 monatliche ZIP-Dateien mit SHA256](sources.txt) aus [Binance Public Data](https://github.com/binance/binance-public-data), USD-M, 5-Minuten-Intervalle, jeweils in UTC. BTC ab Dezember 2024 für den Vorlauf. Vollständiges Kalenderjahr 2025 für BTC, ETH, DOGE, SOL, STX, 1000PEPE und ALGO gegen USDT. Für Altcoins zusätzlich Markpreiskerzen und abgerechnete Fundingraten. Die [deskriptive Auswertung](correlations.csv) über alle Intervalle wurde ergänzend nach dem Hauptlauf berechnet. Einfache Renditen zwischen Eröffnungen derselben Zeitreihe, Beta als Kovarianz mit BTC geteilt durch BTC-Varianz. next_corr ordnet BTC dem nächsten Altcoin-Intervall zu, reverse_corr umgekehrt. Bei fünf Minuten ist ETH mit 0,789 am stärksten gleichzeitig korreliert. 1000PEPE hat ein Beta von 2,00. Der Betrag der verzögerten Korrelation bleibt über alle drei Zeitfenster und sechs Kontrakte unter 0,042. Kleine lineare Zusammenhänge schließen andere Effekte nicht aus.

## BTC05–08 · Zeitfolge und Gruppen

BTC um 00 Uhr strikt außerhalb der vorigen 20 Tageseröffnungen, Richtung +1 nach oben und −1 nach unten. Frühestes Folgesignal vier Tage später. 17 Long und 20 Short. Der Abstand stammt unverändert aus BTC01. Signaltermine bis einschließlich 28. Dezember, damit der Ausstieg in das Jahr fällt.

Nach 5, 15 und 60 Minuten wird die bisherige Rendite jedes Altcoins ab 00 Uhr abzüglich der BTC-Rendite mit der Richtung multipliziert. Die oberen drei Werte bilden strong, die unteren drei lag. Bei Short gilt eine stärkere Abwärtsbewegung als stärker. Gleichstände in Eingabereihenfolge. Alle sechs bilden die Kontrolle. Eintritt jeweils weitere fünf Minuten später, also 00:10, 00:20 oder 01:05 UTC. Austritt nach 72 Stunden. [5 Minuten](legs5.csv) · [15 Minuten](legs15.csv) · [60 Minuten](legs60.csv). follow ist die signierte Bruttorendite, funding der signierte Kostenanteil, beide vor Hebel.

## BTC09–10 · Risiko und Kelly

Bei jedem Signal gehen insgesamt 1 % des aktuellen Modellkontos in isolierte Margin, gleich verteilt. Die übrigen 99 % bleiben unverzinst. Das begrenzt das simulierte Verlustbudget. Der Nominalwert steigt mit dem Hebel. Es ist kein Vergleich bei gleicher Volatilität. Kosten 11 bzw. 22 Basispunkte je Seite inklusive Slippage. Funding nach Einstieg bis einschließlich Ausstieg mit der jeweiligen Markpreiseröffnung, Zeitstempel auf volle Stunde gerundet mit maximal einer Minute Toleranz. Bei Restwert einschließlich geschätzter Verkaufskosten ≤0,5 % des Marktnominals Totalverlust der jeweiligen Teilmargin. Prüfung aller ungünstigen Fünfminutenextreme bis vor den Ausstieg sowie der Ausstiegseröffnungen. Diese Annahme ersetzt keine Börsenabrechnung mit individuellen Marginsätzen, Liquidationsgebühren und realen Ausführungspreisen. Drawdowns berücksichtigen abgeschlossene Körbe.

[Alle Ergebnisse](results.csv) · Gesamtrendite des Sechserkorbs nach Basiskosten, in Klammern Zahl der Barrieren unter 222 simulierten Teilpositionen.

| Messzeit | 3× | 5× | 10× |
|---|---:|---:|---:|
| 5 Min. | −1,54 % (0) | −2,56 % (4) | −4,79 % (54) |
| 15 Min. | −1,49 % (0) | −2,47 % (5) | −4,57 % (52) |
| 60 Min. | −1,47 % (0) | −2,45 % (7) | −4,86 % (55) |

Long allein im Sechserkorb +0,35 bis +1,61 % über neun Basisszenarien. Ein Wechsel zu Long allein wäre eine neue Hypothese. Nach 30 abgeschlossenen Körben bleiben sieben Folgeentscheidungen. Viertel-Kelly auf historischen Margenrenditen mit 1 % Kontodeckel setzt in diesen Fällen aus. Die Nullrendite belegt keinen Vorteil.

## Reproduktion

Python 3.11+, NumPy, pandas, curl. Im Verzeichnis research/btc02-10 mit `sh run.sh` laden, Prüfsummen gegen Anbieter und gespeicherte Liste vergleichen, sieben Tests ausführen und Tabellen erzeugen. Downloads liegen lokal in data/ und gehören nicht in Git. Optional `PYTHONPATH=../btc-lead python crosscheck.py` für die zweite Rechnung über Stückzahlen. Alle 3.996 Positionen einschließlich Kostenvarianten stimmen überein. Diese Rechnung verwendet dieselben Eingangsdaten.
