# OKX X-Perps V1 · Schritt 2: Vorregistrierung

Freigabe der Festschreibung durch Christoph am 01.01.2027 im Chat. **Festgelegt vor Schritt 3.** Nur Paper/Demo, kein Echtgeld. Kein Start eines Demo-Bots durch dieses Dokument.

Zwei getrennte Prüfungen mit getrennten Konten. Ergebnisse werden nicht addiert.

## A · Langsamer Trend (BTC, ETH)

**Regel, unverändert aus #1504**
- Täglich 00:10 UTC, Signal aus abgeschlossenen Binance-Spot-Tageskerzen (BTCUSDT, ETHUSDT).
- Long: Schluss > SMA50 > SMA50 von vor zehn Tagen. Short: Schluss < SMA50 < SMA50 von vor zehn Tagen. Sonst keine Position.
- Ausstieg oder Drehung beim nächsten täglichen Termin, wenn das Signal wechselt. Kein TP, kein nachgezogener Stop.
- Beim Start gilt das aktuelle Signal. Fehlen Kerzen, keine neue Position.

**Größe:** Modellkonto 1.000 USD, je Coin ein Teilkonto mit 500 USD ohne Ausgleich. Nominal beim Einstieg = **0,5 × Teilkonto**, danach feste Stückzahl. Das liegt unter halbem Kelly (0,62 aus der [Diagnose](https://github.com/Achi1984/meridian/pull/3475#issuecomment-8279038664)). Keine Erhöhung während des Tests.

**Kosten im Modell:** 16 bp je Seite (5 bp Gebühr, 1 bp halber Spread, 10 bp Slippage) plus tatsächliches Funding. Stress: 32 bp je Seite. Im Demo-Betrieb zählen zusätzlich die echten Fills.

**Schritt 3, genau ein Lauf:** 21.11. bis 31.12.2026, Start ohne Position. #1504 hat die Regel für diesen Zeitraum eingefroren. Sechs Wochen mit wenigen Trades sind nur eine Plausibilitätsprüfung, kein Bestehen und kein Scheitern. Gegenrechnung durch ChatGPT/Codex.

**Schritt 4, nur nach neuer Freigabe:** Demo-Vorwärtstest über mindestens **sechs Monate**. Das ersetzt die Vorgabe „mind. 200 Trades“, weil die Regel nur rund 14-mal je Coin und Jahr handelt.

| Nach sechs Monaten | Folge |
|---|---|
| Netto > 0, auch im Stress, und Abweichung zum Modell erklärbar | weiter beobachten, Vorlage an Christoph |
| sonst | stoppen und dokumentieren |

**Sofortiger Stopp:** Rückgang des Gesamtkontos um 30 % vom Höchststand, oder Position nicht mit der Börse abgleichbar. Historisch lag der größte Rückgang bei 27,7 %.

Ein positives Ergebnis nach sechs Monaten beruht auf wenigen Trades. Es belegt keinen dauerhaften Vorteil und gibt kein Echtgeld frei.

**Abweichung vom ursprünglichen Auftrag:** Max. 2,50 USD Risiko je Trade, 20 USD Tagesstopp und 100 USD Kill-Switch waren für Scalping gedacht. Die Trendregel hat keinen festen Stop und schwankt stärker, der Stopp bei 30 % entspricht anfangs 300 USD. Ohne Zustimmung von Christoph zu dieser Abweichung startet Schritt 4 nicht.

## B · BTC-Daytrader mit TP1 und TP2

**Regel, unverändert** aus `scripts/research/short_radar.py` auf main 15feb1c0. Läuft bereits als Paper-Bot, hier wird nichts daran geändert.
- 100 USD Nominal je Trade, Stop 1 %, Haltezeit höchstens vier Stunden im 15-Minuten-Takt.
- TP1 bei +1 % schließt 40 %, danach Stop auf Einstand nach Gebühren. TP2 bei +2 % schließt 30 %, der Rest läuft mit 1 % nachgezogenem Stop.

**Stand vor der Festlegung, bereits bekannt:** 32 Abschlüsse bis 31.12.2026, +1,23 USDT nach 8 bp je Seite und vor Funding, ohne die drei besten −7,14.

**Auswertung genau einmal:** sobald 100 Abschlüsse vorliegen, spätestens am 30.04.2027 mit dem dann vorhandenen Stand.
- Netto = gespeichertes Ergebnis nach Gebühren minus nachgerechnetes OKX-Funding. Fehlt Funding, gilt das Ergebnis als unvollständig und nicht bestanden.
- Die Trades 33 bis 100 werden zusätzlich getrennt ausgewiesen, nur sie sind neu.
- Der Bot speichert nur die letzten 100 Abschlüsse. Bei 100 wird der Stand sofort aus Git gesichert.

| Bei 100 Abschlüssen | Folge |
|---|---|
| Netto > 0, **und** ohne die drei besten Trades > 0, **und** Trades 33 bis 100 netto > 0 | Kelly mit Unsicherheitsbereich berechnen, höchstens halbes Kelly, Vorlage an Christoph |
| sonst oder weniger als 100 Abschlüsse bis 30.04.2027 | Stopp empfehlen, Entscheidung durch Christoph |

Liegt die untere Grenze des 90-%-Bereichs für Kelly bei null oder darunter, wird die Größe nicht erhöht.

## Gilt für beide

- Keine Nachjustierung nach Sicht der Ergebnisse. Fehlversuche und technische Ausfälle werden dokumentiert.
- Änderungen an diesem Dokument nur vor dem jeweiligen Ergebnis, mit Datum und Grund.
- Daten bis Oktober 2026 sind bekannt und kein unabhängiger Nachweis.

## Ergänzung vor Schritt 3 · 01.01.2027

Nur offene Datendetails, festgelegt vor jeder Ergebnisrechnung. Regel, Größe und Kosten bleiben gleich.

- Signal: Binance-Spot 1d. Ausführung: Eröffnung der 5-Minuten-Kerze um 00:10 UTC im Binance USD-M Perp. Binance dient als Ersatz für OKX X-Perps.
- Funding: Binance-Archiv, zum Kurs der 5-Minuten-Kerze am Abrechnungszeitpunkt. Funding um 00:00 trifft noch die alte Position.
- Rückgang aus 5-Minuten-Hoch und -Tief je Teilkonto, für das Gesamtkonto zeitgleich aus den ungünstigen Extremen. Das ist vorsichtig gerechnet.
- Ende: Bewertung zum letzten Schluss am 31.12.2026 inklusive Ausstiegskosten. Alle Dateien mit SHA-256 geprüft, bei Lücken Abbruch ohne Ergebnis.
- Code: `research/okx-xperp-v1/step3.py`, vor dem Lauf committet.

**01.01.2027, nach Schritt 3:** Christoph hat den Stopp bei 30 % und das eigene Unterkonto bestätigt. Im Demo-Betrieb bleibt bei fehlenden Tageskerzen eine bestehende Position offen. Der Rückgang wird viermal täglich geprüft.

## Ergänzung Paper-Betrieb · 01.01.2027, vor dem ersten Einstieg

Christoph hat im Chat den Umbau auf einen reinen Paper-Bot, Merge und Start nach bestandener Prüfung freigegeben. Er ersetzt vorerst den Demo-Betrieb aus Schritt 4. Regel, Größe, Kosten, 30-%-Stopp und Kriterien bleiben gleich.

- **Beginn 02.01.2027 00:00 UTC**, erster möglicher Einstieg 00:10 UTC. Auswertung nicht vor dem 02.07.2027.
- Ausführung zur Eröffnung der 5-Minuten-Kerze um 00:10 UTC von `BTC-USD_UM_XPERP-310404` und `ETH-USD_UM_XPERP-310404`, Funding von OKX. Signal weiter aus Binance-Spot-Tageskerzen.
- Basis mit 16 bp und Stress mit 32 bp je Seite laufen als zwei getrennte Bücher mit je 1.000 USD.
- Ein verspäteter Lauf holt die Kerzen nach. Die Entscheidung nutzt nur Tage, die vor dem Termin abgeschlossen waren. Fehlen Daten, bleibt der Stand stehen.
- Der 30-%-Stopp wird auf jeder 5-Minuten-Kerze geprüft und zur nächsten Eröffnung ausgeführt, danach kein Einstieg mehr.
- Echte Fills und Teilfüllungen werden nicht geprüft. Die Bedingung „Abweichung zum Modell erklärbar“ entfällt dadurch.
