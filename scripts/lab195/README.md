# V12.191–195 · Volumen vor dem Ausbruch (#2245)

191 ist eine vom Backtest getrennte OKX-Stichprobe. Sechs Beobachtungen
je Markt am besten Bid. Modellgröße 1.000/12 USDT, auf Lot abgerundet.
Zwei getrennte Indizien für Ausführbarkeit in den folgenden zehn Sekunden:
Verkäufe unter dem Bid und Verkäufe am Bid mindestens in Höhe des sichtbaren
Bestands plus eigener Modellgröße. Keine echte Order, keine Kenntnis der
Warteschlange, Stornos, versteckter Liquidität oder Latenz. Kein Fill-Nachweis.

192 auf Binance USD-M (BTC, ETH, SOL): abgeschlossene 15-Minuten-Kerze
vollständig innerhalb der vorherigen 24 Kerzen, Schluss in der oberen Hälfte,
Volumen mindestens zweimal Median der vorherigen 96 Kerzen. Long zum nächsten
Open, auch bei einer Eröffnung über dem vorherigen Hoch (separat gezählt).
Ausbruch = höheres Hoch in den folgenden 16 Kerzen, auch nach Stopp.
193 verlangt zusätzlich positive OI-Änderung von −20 bis −5 Minuten,
mindestens 55 % Taker-Käufe und letzten früheren Funding-Satz ≤ 1 bp.
Fehlendes OI sperrt nur den Filter. 194 nutzt dieselben Einstiege wie 193.
Nach +1,5 % gilt ab nächster Kerze ein nachgezogener Stopp 0,75 % unter
dem erreichten Hoch, mindestens am Einstieg. Kurslücken zum schlechteren Open.

195 vergleicht zwei bekannte historische Jahre, je ab 01.12.2024 bzw.
01.12.2025 UTC mit neuem Start von 1.000 USDT, 25 % des festen Drittels
je Markt. Gemeinsame 4h-Fenster ab 192 auch bei Stopp oder Ablehnung.
Grundstopp 1,5 %. Kosten je Seite 5 bp Gebühr und 3 bp Slippage,
historisches Funding an folgenden Kerzenöffnungen. Stress verdoppelt nur
Handelskosten. Ohne drei entfernt separat die größten positiven Nettotrades.
Kein Vorwärtstest und keine automatische Freigabe.
