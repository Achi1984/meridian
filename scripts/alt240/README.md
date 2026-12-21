# V12.73–78 · Reversal über 240 Minuten

[ENA Paper](https://github.com/Achi1984/meridian/tree/v12-ena-240) · [ETC Vorwärtstest](https://github.com/Achi1984/meridian/tree/v12-etc-240) · [LTC Vorwärtstest](https://github.com/Achi1984/meridian/tree/v12-ltc-240) · [Vergleich](comparison.csv)

Ab 21.12.2026 10:45 Wien, drei getrennte Simulationen mit je 1.000 USDT, keine Orders. Long nach dem bestehenden Reversal-Signal auf abgeschlossenen OKX-Viertelstunden. Einstieg am nächsten simulierten Open mit maximal 1.000 USDT und höchstens dem verfügbaren Kapital. Ausstieg nach 16 Kerzen ohne vorzeitigen Stop. Buchungen folgen der Kerzenbestätigung. STOP im jeweiligen Kontozweig pausiert die Veröffentlichung. Nach Wiederaufnahme werden fehlende Kerzen nachgerechnet. Das Konto bleibt von Vergleichen unabhängig. Ereignisse liegen unter events, der letzte Stand in state.json.

## Vergleich nach Kosten

Archiv 17409008188 vom 22.10. bis 20.12.2026, 100 Kerzen Vorlauf und getrenntes zweites Fenster ab 03.12. Fixer Vergleichsbetrag 1.000 USDT pro Signal. 0,07 % pro Seite inklusive angenommener Slippage plus historisches Funding bis einschließlich Ausstieg. Stress verdoppelt Handelskosten bei gleichen Ausführungen. Keine Portfoliorendite, keine unabhängige Bestätigung nach der rückblickenden Coin-Auswahl.

| Netto in USDT | ENA (62) | ETC (19) | LTC (20) | 46 Märkte (1.547) |
|---|---:|---:|---:|---:|
| 240 Minuten | 258,76 | 121,64 | 105,41 | −871,97 |
| Sicherung ab 1 % | 78,34 | 74,17 | 75,07 | −2.160,73 |
| ab 1,5 % | 175,80 | 94,69 | 75,07 | −1.526,70 |
| ab 2 % | 212,17 | 135,10 | 104,14 | −1.288,30 |
| ab 3 % | 220,88 | 135,10 | 135,87 | −1.111,72 |
| ATR | 266,22 | 121,75 | 105,13 | −1.044,90 |
| Teilverkauf | 224,38 | 130,60 | 118,75 | −1.198,72 |

V12.75 sichert nach Rückgabe der Hälfte des höchsten Netto-Schlussgewinns. V12.76 zieht ab 1 % netto einen Abstand von zwei ATR14 vom höchsten Netto-Schlussgewinn nach und senkt die Schwelle nie. V12.77 verkauft ab 2 % netto einmal die Hälfte. Ausführung jeweils am nächsten Open, spätestens nach 240 Minuten. Kurslücken können Gewinne aufzehren. Alle nutzen dieselben Einstiege und keine vorzeitige Wiederanlage. Im Vorwärtsbetrieb speichert jeder Abschluss diese Varianten unter paired mit der tatsächlichen simulierten Positionsgröße. Fehlende Ergebnisse sind kein Nullgewinn.

V12.78 markiert Signale bei mindestens doppeltem Medianvolumen, höchstens doppelter medianer absoluter Kerzenrendite pro Kontrakt (jeweils vorherige 96 Kerzen) und BTC über vier Stunden mindestens −1 %. Die Liquiditätsnäherung ersetzt keine Orderbuchtiefe. selected ist eine Teilmenge ohne Nachrücken. Bei fehlender BTC-Historie bleibt die Auswahl unbekannt. Mit Filter und festem Ausstieg bleiben 927 Abschlüsse mit −1.947,66 USDT. Kein Einsatz als Handelssperre.

Die CSV enthält all und selected, die beiden Fenster, Stress ohne besten UTC-Einstiegstag (ex_day), ausgeschlossene offene Paare (pending), gerettete Verluste (saved) und gekürzte Gewinner (harmed). TOTAL summiert parallele Signale. Reproduktion im Repository mit Python 3.

```sh
export PYTHONPATH=scripts/alt240:scripts/reversal240:scripts:scripts/v12
python3 -m unittest discover -s scripts/alt240
python3 scripts/alt240/compare.py final.zip
```
