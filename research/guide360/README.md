# Guide360 · Frühstopps, WLD-Transfer und Positionsgröße

**Keine Aktivierung.** Der primäre Schlusskursfilter verschlechtert die Frühstoppquote in beiden Marktgruppen. Das WLD-Ausstiegssignal verbessert viele einzelne Trades, verschlechtert aber die Gesamtsumme auf den zehn anderen Coins. Volatilitätsabhängige Größen reduzieren die Verluste im Transfer bei gleicher Nominalsumme.

[Prüfplan](PLAN.md) · [50 Einzelprüfungen und Zusatzkontrolle](Ergebnisse.md) · [Datenlauf](https://github.com/Achi1984/meridian/actions/runs/53190066815). Historische Binance-USD-M-Simulationen. Die Märkte und Zeiträume überlappen sich. Mehrfachvergleiche und nachträgliche Teilgruppen liefern keine unabhängige Bestätigung. Sämtliche Summen betreffen Einzeltrades, keine realisierbare Kontorendite.

## GT131–150 · Was lässt sich vor dem Einstieg erkennen?

GT131–140 verwenden die 20 Märkte aus [Guide110](../guide110) ab 2024. GT141–150 verwenden die zehn zusätzlichen Märkte aus [Guide210](../guide210) ab 2022 mit den dortigen sechs ausgeschlossenen Marktjahren. Ende jeweils November 2026. Archivprüfsummen für alle 104 verwendeten Marktjahre gegen die Vorläufe geprüft. Fundings und Kosten aus den ursprünglichen Trades, 8 bzw. 16 Basispunkte je Seite. R misst das anfängliche Risiko einschließlich geplanter Kosten. Ein Stopp in den ersten sechs Vierstundenkerzen gilt als früh. Die fünf kurzen Schlussbewertungen am Stichprobenende im Transfer zählen nicht als Stopps.

Die Regeln entfernen ursprüngliche Signale ohne Nachbesetzung. Verwendet werden ausschließlich abgeschlossene Kerzen und frühere Einstiege. Die Spalten vermieden, Gewinner und GewinnR zählen gestrichene Frühstopps, gestrichene profitable Trades und deren entgangene positive R. Δ und Δ2× messen die Nettoänderung. Entscheidend ist auch die Quote unter den verbleibenden Trades.

- Schluss entfernt Long-Signale unterhalb des obersten Viertels der Signalspanne und Short-Signale oberhalb des untersten Viertels. Genau auf der Grenze bleibt der Trade. Schluss2025 ist die Teilmenge des bekannten Verlustjahres.
- Abstand unter 0,5 ATR zum vorigen 55-Kerzen-Extrem, Körper unter halber Kerzenspanne, Spanne über 2 ATR, Volumen unter dem Median der 20 vorherigen Kerzen sind getrennte Ausschlusskriterien.
- Dichte zählt mindestens drei strikt frühere gleichgerichtete Originaleinstiege im jeweiligen Panel in den letzten 24 Stunden. BTC bezeichnet einen entgegengesetzten BTC-Lauf von mehr als 2 % in 168 Stunden. Schluss+Abstand verlangt beide Ausschlussgründe.
- Die Schlussregel streicht 152 von 446 frühen Stopps und 229 Gewinner. Die Quote steigt von 22,41 auf 22,84 %. Auf den Transfermärkten steigt sie von 23,53 auf 24,19 %. Die Spannenregel senkt beide Quoten, kostet aber 133,71 und 183,49 R.
- Nachträgliche Zusatzkontrolle der 160 bereits ausgeführten Trendtrades aus [Guide310](../guide310) 2025. Bei 100 USDT je Einstieg und 11 bp je Seite verschiebt Schluss+Abstand die Summe von −116,83 auf +10,80 USDT. 14 Frühstopps und sechs Gewinner entfallen. Frei gewordene Plätze bleiben leer. Über alle Jahre steigt die Netto-R-Summe mit der Kombination in beiden Panels, die Frühstoppquote der Transfergruppe steigt jedoch ebenfalls. Die günstige Teilperiode rechtfertigt keine Regeländerung.

## LF91–110 · Übertragung auf zehn weitere Coins

Identische [WLD-Basis](../guide260/prepare.py) je Markt für Januar bis November 2024, 2025 und 2026. 30-Minuten-Ausbruch, 2 % Stop, 6 % Ziel, Gegensignal oder höchstens 24 Stunden. Die Ausgangspositionen bleiben unverändert. Die [Guide310-Warnung](../guide310) nutzt einen BTC-Stundenimpuls von mindestens 1 % bei fallendem Open Interest. Das ist ein Näherungswert, kein Beleg einer Liquidation. Bei erstem Gegenalarm während der Haltedauer wird zum nächsten Halb-Stunden-Open strikt vor dem regulären Ende geschlossen. Keine vorgezogenen Folgeeinstiege. Funding bis zum jeweiligen Ausstieg zum Open angenähert. 100 USDT Nominal je Trade, 11 bzw. 22 bp je Seite.

714 von 9.619 Trades erhielten einen früheren Ausstieg. 431 Verbesserungen summieren sich auf +627,37 USDT, 283 Verschlechterungen auf −690,54. Netto −63,17 USDT. Vier der zehn Coins verbessern sich, alle zehn bleiben insgesamt negativ. Long gewinnt 67,28, Short verliert 130,45. 2026 allein kostet die Änderung 143,52 USDT. LF102 wiederholt nur die WLD-Kontrolle. LF108–110 entfernen den besten Coin, das beste Jahr bzw. die vorgezogenen Ausstiege des besten UTC-Tags (19944 entspricht dem 9. August 2024). Δex1 lässt die beste einzelne Verbesserung weg.

## PF91–100 · Kosten und Größen

Auf den ursprünglichen Ausstiegen werden 100 USDT je Einstieg mit der dynamischen Größe verglichen. Bei festem Stop entspricht der konstante Einsatz 2 USDT geplantem Kursrisiko vor Kosten und Lücken. Die dynamische Größe ist das Minimum aus 100 und 0,5 geteilt durch die Populationsstandardabweichung der letzten 48 abgeschlossenen einfachen Halb-Stunden-Renditen. Bei Null gilt 100. Nominal ist der kumulierte Einsatz. gleich11 skaliert den festen Einsatz nachträglich auf dieselbe Nominalsumme. NettoBP ist das Netto je umgesetztem Einstiegsnominal bei 11 bp. Ersparnis ist der Unterschied zwischen 5 und 11 bp pro Seite bei unveränderten Fills. 5 bp sind nur ein Kostenszenario ohne Nachweis erreichbarer Maker-Preise.

Bei gleichem kumuliertem Einsatz verbessert sich der Transfer von −1.212,34 auf −926,04 USDT. Bei WLD steigen +20,12 auf +72,88 USDT. Im Stress mit 22 bp verliert auch die dynamische WLD-Variante 93,95 USDT.

## Reproduktion mit Python 3.12 im Forschungsordner

```sh
python -m unittest -v
python study360.py > Ergebnisse.md
```

Der lokale Lauf verwendet features.csv, die elf Coin-Dateien und unveränderte Geschwisterordner. Zum Neuaufbau in einer Arbeitskopie zuerst die drei part-Dateien in guide260 nach dessen Anleitung erzeugen. Dann fetch360.py mit 0 bis 9 aufrufen und Standardausgabe jeweils in part0 bis part9 speichern. python prepare360.py erzeugt die Eingaben erneut. [Archivprüfsummen](pins.json) und CSV-Dateien mit dem gespeicherten Stand vergleichen.

Optional für cross360.py [Claudes Kerzenprüfung](https://github.com/Achi1984/meridian/actions/runs/53189982022) als candle_ref.py und [Copilots Größenberechnung](https://github.com/Achi1984/meridian/blob/ccbd8e853aa760aa1edd4f0b77991653255c6014/research/guide360-copilot/vol_ref.py) als vol_ref.py ablegen. Die Gegenrechnungen ergaben Übereinstimmung bei 3.439 Kerzen und 10.830 Größen. Das prüft diese Funktionen, nicht den gesamten Backtest.
