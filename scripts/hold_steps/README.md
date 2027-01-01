# Halten mit gestaffelter Risikoquote

[Vorab festgelegte Regeln](https://github.com/Achi1984/meridian/issues/2263) · [Ergebnistabelle](comparison.csv) · [Eingabe aus #2261](https://github.com/Achi1984/meridian/actions/runs/51116137425)

Bekannte historische Daten, 1.000 USD Startwert je Instrument und Fenster. Keine Parameterwahl nach Ergebnis. Die Märkte wurden nach früheren Tests ausgewählt. Die Fenster sind keine unabhängige Bestätigung.

## Messung

BTC und ETH sind Spotpreisreihen in USD, GLD und QQQ sind ETF-Näherungen für Gold und Nasdaq-100. Adjustierte Yahoo-Tageskurse ab 2016, bei ETH ab November 2017. ETH hat zu wenig Vorlauf für 2018–2021. Krypto verwendet Kalendertage, ETFs Börsentage. Fenster starten getrennt mit dem bis dahin bekannten Signalzustand.

- hold hält durchgehend. ladder wechselt zwischen 100, 75, 50 und 25 Prozent. Zwei Schlüsse unter 98 Prozent des jeweiligen 200-Tage-Mittels reduzieren die Zielquote um eine Stufe. Zwei über 102 Prozent erhöhen sie. Das Mittel enthält den aktuellen Schluss. Jedes Paar zählt einmal. Im Band endet die Zählung. Der Handel erfolgt zur Eröffnung zwei Sitzungen nach dem Signal. Zwischen Wechseln bleiben Stückzahlen konstant.
- usd hält so viele Stücke, dass der tägliche Marktwert vor der Schlussliquidation im Mittel dem der Stufen entspricht. weight gleicht stattdessen den mittleren Anteil am aktuellen Vermögen vor Verkaufsreserve ab. Beide kaufen nur einmal, halten Cash unverzinst und brauchen zur Kalibrierung den gesamten Zeitraum. Sie dienen ausschließlich der nachträglichen Einordnung.
- Je Seite für Krypto 10 Basispunkte Gebühr, 5 halber Spread und 10 Slippage. Bei ETFs 2, 4 und 4. mult 2 verdoppelt diese Modellannahmen und berechnet die Mengen neu. Spot ohne Funding, Fondsaufwand im Kurs. Keine Steuern, Wechsel- oder Verwahrkosten, Bruchstücke erlaubt. cost enthält Eröffnung, Wechsel und Schlussverkauf. net ist der Gewinn in USD nach diesen Kosten. dd ist der maximale Rückgang in Prozent auf Tagesschlussbasis mit einfacher Verkaufsreserve zum jeweiligen Tarif. Keine Intraday-Messung.
- changes zählt Wechsel ohne Start und Ende. avg_usd ist der mittlere Marktwert, avg_pct die mittlere Anlagequote. Prozentangaben beziehen sich auf das Vermögen, nicht auf eine garantierte Verlustgrenze.

## Befund

Nur BTC und QQQ 2022–2025 schlagen Halten und die USD-Kontrolle bei Netto und Rückgang zu beiden Kostensätzen. Beide scheitern 2018–2021. Gold bleibt beim Netto in beiden Zeiträumen hinter den passiven Vergleichen. ETH 2022–2025 benötigt bei Basiskosten passiv 1.005,36 USD, um den mittleren Kapitaleinsatz der Stufen zu erreichen. Deshalb ist diese eine Rechnung ohne Kredit unmöglich. Bei doppelten Kosten sinkt auch das investierte Vermögen der Stufen, die passive Kontrolle wird möglich. Kein Markt besteht über beide Fenster.

## Reproduktion

Mit Python 3.12 im Verzeichnis der Studie zunächst `python -m unittest -v`, dann `python steps.py /pfad/regime-research.zip`. Die Eingabe muss die Originaldatei inputs.json mit der im Code geprüften SHA-256 enthalten. Das GitHub-Artefakt ist zeitlich begrenzt. Ein neuer Kursabruf ersetzt die Originaldaten nicht. Die CSV bleibt im Repository, steps.json enthält zusätzlich die Wechselzeitpunkte.
