# OKX X-Perps Intraday V1 · Schritt 1: Vorarbeit und Hypothese

Stand 01.01.2027. Auftrag von Christoph im Chat. **Nur Hypothese, kein Test, keine Renditen berechnet.** Nur Paper/Demo.

Ziel: Hat Intraday-Handel auf OKX X-Perps (BTC, ETH) mit 5 bis 60 Minuten Haltezeit und 1.000 USD Modellkonto nach Kosten einen Vorteil?

## Was bereits gescheitert ist

| Studie | Regel | Ergebnis |
|---|---|---|
| [btc-scalp-paper](paper-review-2026-12-30/BTC.md) | 20-Minuten-Ausbruch mit Volumen | 192 Abschlüsse, −51,98 USDT, PF 0,123. Auch ohne Gebühren −21,26 |
| [QH-Imbalance V1](PERPETUAL-QUARTER-HOUR-BOUNDARY-IMBALANCE-STRATEGY-V1-RESULT.md) | Orderfluss zur Viertelstunde | +2,53 % brutto, −34,75 % netto |
| [QH-Imbalance V2](PERPETUAL-QUARTER-HOUR-BOUNDARY-IMBALANCE-STRATEGY-V2-RESULT.md) | dasselbe, seltener gehandelt | −8,12 % netto, vor Kosten bereits negativ |
| #1499, #1504 | Ausbrüche und Rückeroberung der Spanne | netto negativ |
| #1508 | ETH/BTC-Schocks, US-Eröffnung | alle vier Regeln netto negativ |
| #2186, #2275 | Vorlauf BTC und Nasdaq | V12.31 netto negativ, #2275 0 von 280 bestanden |
| #2287, #2291 | CPI, NFP, Fed | #2287 ohne bestandene Variante, #2291 ohne Handelsfreigabe |

**Lehren.** Häufiges Handeln verliert an den Kosten. Seltener handeln reicht nicht, wenn das Signal vor Kosten nichts verdient. Nötig ist ein benennbarer Grund für vorübergehenden Kursdruck.

## Hypothese: Rücklauf nach dem Verfall der Deribit-Optionen

Deribit-Optionen laufen um 08:00 UTC aus. Der Abrechnungspreis ist der Mittelwert des Index von 07:30 bis 08:00 UTC. Market Maker mit negativem Gamma müssen sich davor in Richtung der Kursbewegung absichern. Mit dem Verfall entfällt dieser Bedarf.

> An Verfallstagen mit hohem auslaufendem Open Interest nahe am Kurs läuft die Bewegung von 07:00 bis 08:00 UTC auf BTC und ETH in den folgenden 60 Minuten teilweise zurück, und zwar um mehr als die Handelskosten.

**Beleg.** Weiss, Gaudiosi, Zhou, Webb, *Bitcoin option expiration, gamma exposure, and intraday price reversals*, Finance Research Letters 107 (2026), 110340, [DOI](https://doi.org/10.1016/j.frl.2026.110340). Nach Abstract und Zusammenfassungen Dritter: BTC-Spot, 2021 bis 2023, Rücklauf binnen rund 90 Minuten, im obersten Zehntel des Open Interest nahe am Kurs. Den Volltext konnte ich nicht öffnen.

**Was anders ist**

- Auslöser ist ein fester Termin mit erzwungenen Absicherungsgeschäften, kein Ausbruch, Volumen- oder Orderfluss-Signal.
- Höchstens ein Einstieg je Coin und Tag.
- Duplikatprüfung: in `*.md`, `*.py`, `*.js` und `*.yml` auf main kein Treffer zu Deribit, Max Pain, Gamma-Exposure oder Optionsverfall. In PRs kein Treffer zu Deribit. #822 und #823 nennen Deribit nur als Quelle zu Futures und Basis.

## Risiken vor dem Test

1. **Größe unbekannt.** In den zugänglichen Quellen steht keine Angabe in Basispunkten. Maker-Einstieg und Taker-Ausstieg kosten 7 bp vor Spread und Slippage, im Stress 14 bp.
2. **Zu wenige Fälle.** Das oberste Zehntel ergibt etwa 36 Tage je Jahr und Coin. Über 2021 bis 2026 sind das höchstens rund 219 je Coin, vor Bewegungsfilter und nicht gefüllten Orders. 200 Trades sind nur mit BTC und ETH zusammen realistisch. Beide laufen oft gleich, die Zahl unabhängiger Fälle ist also kleiner.
3. **Andere Ursache möglich.** 08:00 UTC ist auch Funding-Termin. Kontrolle: dieselbe Regel um 00:00 und 16:00 UTC sowie an Tagen mit niedrigem Open Interest.
4. **Nähe zu bekannter Kurzfrist-Umkehr.** Die [QH-Auswahl](PERPETUAL-QUARTER-HOUR-BOUNDARY-IMBALANCE-V1-SELECTION.md) nennt dafür nur etwa 1,3 bp brutto. Ohne deutlichen Abstand zur Kontrolle gilt die Idee als widerlegt.
5. **Abweichung von der Quelle.** Die Studie beschreibt vor allem Rückgänge mit Erholung, BTC und bis zu 90 Minuten. ETH, Short-Seite und 60 Minuten sind eine Übertragung.

## Daten

- Erreichbar geprüft: 1-Minuten-Kerzen BTCUSDT von Binance (Archiv), Instrumentliste von `eea.okx.com`, Deribit-Abrechnungen und abgelaufene Optionen.
- **Offen:** historisches Open Interest je Ausübungspreis. Ist es nicht verlässlich rekonstruierbar, wird der Ersatz vor jedem Ergebnis festgelegt oder der Test entfällt.
- X-Perps gibt es erst seit April 2026. Binance dient als Ersatz, Abweichungen werden ausgewiesen.
- Die Kursjahre wurden in MERIDIAN bereits für andere Studien genutzt. Sie sind **kein unabhängiger Nachweis**. 2021 bis 2023 ist zudem der Zeitraum der Studie.

## Nächster Schritt

Schritt 2 (Vorregistrierung mit Gate aus dem Auftrag) beginnt erst nach Freigabe durch Christoph. Zählt als neue Handelsidee der Woche.
