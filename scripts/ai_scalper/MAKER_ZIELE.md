# Meridian · Ziele für den nächsten Maker-Papertest

Festgelegt am 20. Dezember 2026 für Christoph. Codex koordiniert die Auswertung.
Der Plan ändert keine laufende Strategie und erteilt keine Freigabe für Echtgeld.

## Ausgangslage

Am 20. Dezember um 21:39 Uhr Wiener Zeit lag V2 bei −5,262888 USDT und
V3 bei −2,228057 USDT. Beide Kontostände enthalten eine historische Nachrechnung.
Seit dem damaligen Start lagen zwei abgeschlossene, bei V3 blockierte
V2-Trades vor. Sie verloren zusammen 3,032884 USDT. Die historische
ETH-Differenz von 0,001947 USDT bleibt aus der Vorwärtsauswertung heraus.
Das sind bekannte Beobachtungen. Sie zählen nicht als neue Testfälle.

## 1. Volumenfilter unter gleichen Bedingungen prüfen

V2 ohne Volumenfilter bleibt Kontrolle. V3 mit 50 % bleibt der vorab
festgelegte Hauptvergleich. 30 % und 75 % sind zusätzliche Testvarianten.
Bezugsgröße ist der Median der vier vorherigen, getrennten 60-Sekunden-Umsätze.
Beim Auftrag und bei offenen, ungefüllten Limits gilt für alle drei Filter
weiter das Zehnfache des Orderwerts an Umsatz in zehn Sekunden.
Keine rückwirkende Stornierung einer Ausführung.

Für den Vergleich vier isolierte Paperkonten mit je 1.000 USDT vorsehen.
Alle erhalten dieselben zeitlich geordneten Marktdaten und dieselben
Maker-Gelegenheiten. Positionsgröße, Tageslimit, Kostenmodell und
Ausstiegsregeln bleiben vergleichbar. Die laufenden Konten bleiben unverändert.
Der neue Messzeitraum startet erst mit dem ersten gemeinsamen, protokollierten
Tick nach Einrichtung aller Varianten. Vorlauf dient nur den Indikatoren.
Startzeit, Codeversion, Parameter und fehlende Sekunden je Lauf festhalten.

## 2. Nettoergebnis und Risiko gemeinsam bewerten

- Erste Zwischenbilanz nach 10 abgeschlossenen V2-Trades, die V3 blockierte.
- Erste Auswahl frühestens nach 30 UTC-Tagen, 100 geschlossenen V2-Trades
  und 30 abgeschlossenen V2-Trades, die V3 blockierte. Bei zu wenigen Fällen
  weiter beobachten. Die Schwellen sind Arbeitsziele, kein Signifikanznachweis.
- Pro Konto Netto-PnL in USDT, abgeschlossene Trades, offene Positionen,
  Gebühren, Spread, Slippage, Funding und maximalen Rückgang vom bisherigen
  Kontohöchststand ausweisen. Kosten im Ausführungspreis nicht erneut abziehen.
  Fehlendes Funding gesondert markieren. Ohne belastbare Kosten und Bewertung
  offener Positionen keine Auswahl treffen.
- V3 muss netto positiv sein, V2 schlagen und höchstens den maximalen
  prozentuellen Drawdown von V2 aufweisen. Gegenprobe ohne den größten
  vermiedenen Verlust. Der Vorteil aus blockierten Trades muss positiv bleiben.
- Für jeden blockierten Einstieg Signalzeit, Coin, Richtung, Filtergrund,
  Ausführung und Nettoergebnis der Kontrolle festhalten. Ungefüllte Aufträge
  getrennt zählen. Offene Fälle nicht als Gewinn werten. Vermiedene Verluste
  abzüglich entgangener Gewinne und die tatsächliche Kontodifferenz separat
  ausweisen. Bei Lücken oder unklarer Zuordnung keine belastbare Bilanz melden.
- Eine erst nach Sichtung ausgewählte Variante auf einem neuen, zeitlich
  getrennten Zeitraum unter denselben Kriterien bestätigen. Keine automatische
  Umstellung der bisherigen Bots.

## 3. Kosten und Einstiege verbessern

Zuerst die Kosten je 1.000 USDT ausgeführtem Umsatz pro Coin und Richtung
zerlegen. Das nächste Experiment verändert genau eine Regel. Arbeitsziel
sind 10 % geringere Ausführungskosten je Umsatz bei höherem Nettoergebnis
und ohne größeren Drawdown. Anschließend Verlustmuster bei BTC, ETH und
SOL einzeln prüfen. Eine Regel nur auf einem neuen Testfenster bewerten.

## 4. Scanner und Handelbarkeit getrennt messen

Über sieben Tage alle vorgesehenen Fünf-Minuten-Zeitfenster auswerten.
Fehlende Veröffentlichungen als Ausfall zählen. Arbeitsziel sind mindestens
99 % der Zeitfenster mit mindestens 990 eindeutigen Rängen und 940 aktuellen
Primärkursen. Vollständige 1.000er-Läufe, Rangkonflikte, HTTP 429 und alte
Kurse separat ausweisen. Die Abdeckung ist kein Nachweis der Handelbarkeit.

Für die Top 100 je Zeitfenster bestätigte Marktidentität, aktuelle 5- und
15-Minuten-Kerzen sowie ausführbare Kauf- und Verkaufstiefe für 100 USDT
getrennt zählen. Ziel ist eine nachvollziehbare Entscheidung für jeden
Kandidaten. Fehlende Daten schließen neue Testeinstiege aus. Vergleichskurse
allein lösen kein Signal aus.
