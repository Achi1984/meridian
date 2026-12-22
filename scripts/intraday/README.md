# Minutenanalyse von Vorlauf und Überreaktion

[Regeln](https://github.com/Achi1984/meridian/issues/2274#issuecomment-7964083530) · [Korrektur vor Abruf](https://github.com/Achi1984/meridian/issues/2274#issuecomment-7964086936) · [Korrelation und Beta](lag.csv) · [Ergebnisse je Handelsregel](screen.csv)

**Ergebnis.** Keine der 280 Kombinationen rechtfertigt einen Hebeltest. Bei Fortsetzung war der mittlere Nettoertrag über beide Handelsseiten in jeder Hälfte für jede Kombination negativ. Drei Gegenbewegungen waren in beiden Hälften nach einfachen Kosten positiv. Alle drei hatten zu wenige Fälle und verloren in mindestens einer Hälfte unter Stress. Die Auswertung gilt für diese Handelszeiten, Schwellen, Haltezeit und Modellkosten.

## Beobachtungen

- NQ zu ETH nach einer Minute Wartezeit, Fortsetzung. 155 Long und 139 Short in Hälfte 1, 141 Long und 130 Short in Hälfte 2. Netto im Mittel −56,03 und −50,80 Basispunkte pro Trade. Überreaktion mit fünf Minuten Wartezeit ergab brutto +5,03 bzw. +4,66 und netto −46,53 bzw. −47,08 Basispunkte.
- Unter den Gegenbewegungen mit zwei positiven Netto-Mittelwerten waren ETH zu NQ nach fünf Minuten (15 und 11 Trades), BTC zu NQ nach 60 Minuten (18 und 11) und BTC zu ES nach 60 Minuten (5 und 2). Die beiden Hälften bleiben getrennt. Es handelt sich um alternative Simulationen mit überlappenden Signalen.
- Korrelation r und Regressionssteigung beta mit Konstante betreffen jeweils die frühere einminütige Schlussrendite der Quelle und die spätere des Ziels. Weder Kausalität noch ein handelbarer Preisvorsprung folgen daraus.

## Daten und Grenzen

1. Hälfte 24.11.–07.12.2026, 2. Hälfte 08.–21.12.2026. Nur XNYS-Kernzeiten in New York, neun und zehn Sitzungen mit insgesamt 7.230 erwarteten Minuten pro Markt. Schlusszeiten einschließlich Frühschluss laut Börsenkalender. Kein Auffüllen. Der Nenner pro Hälfte ist die Anzahl geplanter Minuten. Vollständige Fünfminutenblöcke für Signal auf beiden Märkten und Haltedauer im Ziel. Lücken während der reinen Wartezeit sind erlaubt.
2. Yahoo-Minuten NQ=F (Nasdaq-100), ES=F (S&P 500), GC=F (Gold), SI=F (Silber), CL=F (WTI). Keine geprüften Einzelkontrakte oder Rollkorrekturen. DX=F lieferte null Minuten. DX bezeichnet deshalb ausschließlich den ETF UUP mit 5.688 Minuten, unter der 90-%-Grenze in beiden Hälften. BTC und ETH sind Binance-Spotkurse in USDT. Nur dimensionslose Renditen verglichen. Kein Nachweis realer Ausführbarkeit oder Verfügbarkeit für Leerverkäufe.
3. Im Handel alle fünf Minuten ein Signal ab 10 bp absolut. Follow handelt in Richtung der Quelle. Reversal handelt dagegen, falls sich das Ziel gleichgerichtet mindestens 20 bp und mindestens 1,5-mal so stark bewegt hat. Nach 1, 5, 15, 30 oder 60 vollen Minuten Wartezeit ab Blockende zum nächsten Open einsteigen, fünf Minuten halten. Keine Addition über Wartezeiten oder Paare.
4. Ein Basispunkt entspricht 0,01 %. Mittel je Trade relativ zum Einstieg, ohne Hebel. Kosten pro Seite inklusive Gebühren, halbem Spread und Slippage in bp 25 Krypto, 2 Aktienindex-Futures, 4 Rohstoff-Futures und 10 UUP. Ausstieg zum jeweiligen Ausstiegswert belastet. Zuzüglich 3 bp je Short als pauschale Annahme. Stress verdoppelt alle Kosten. Keine historischen Leih- oder Fundingreihen, Margin oder Liquidationssimulation.
5. Mindestens 90 % Abdeckung je Markt, acht aktive Tage, 30 Fälle je Seite und positive Stressmittel für beide Seiten pro Hälfte. Zusätzlich einseitiger exakter Vorzeichenwechsel der Tagesergebnisse unter Stress über alle 19 Sitzungen bei angenommener unabhängiger Vorzeichensymmetrie, Holm über 280 Kombinationen. Keine Trades in einer Hälfte ergibt p=1. Die kurze Stichprobe kann kleine Effekte nicht ausschließen.

## Reproduktion

Der [Abruf](https://github.com/Achi1984/meridian/actions/runs/51145562555) archivierte inputs.json im zeitlich begrenzten Artefakt 17583472364. Mit Python 3.12 im Repository-Stamm die entpackte Datei bereitstellen. report.py prüft die festgeschriebene SHA-256. collect.py dokumentiert den Abruf, ein erneuter Abruf kann einen anderen Stand liefern.

```sh
python -m unittest discover -s scripts/intraday -v
python scripts/intraday/report.py
diff -u scripts/intraday/lag.csv lag.csv
diff -u scripts/intraday/screen.csv screen.csv
```

Der Lauf liefert zusätzlich statistics.csv, trades.csv mit Trefferquoten und schlechtesten Trades sowie ledger.csv mit nullbasierten Minuten ab Sitzungsbeginn. Keine Schnittstelle zu Orders oder Konten.
