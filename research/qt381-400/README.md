# QT381–400 · Altcoin-Stärke nach BTC-Liquidationsmeldungen

[Festlegung #3608](https://github.com/Achi1984/meridian/issues/3608) · [Konten](accounts.csv) · [Entscheidungen](ledger.csv) · [BTC-Abhängigkeit](exposure.csv)

**Entscheidung** · Kein Einsatz. Das Abziehen der geschätzten BTC-Reaktion verbessert die Rendite in diesem Versuch nicht. Alle zwölf Kelly-Konten bleiben ohne Zuteilung. Die bekannte, auf Monatserste beschränkte Stichprobe liefert keine unabhängige Bestätigung.

## QT381–385 · Gleicher Kalender

Signalstunden von [BTC131–140](https://github.com/Achi1984/meridian/pull/3617). Auf sechs Binance-USD-M-Märkten ETH, SOL, DOGE, STX, 1000PEPE und ALGO werden jeweils zwei Long- und zwei Short-Positionen simuliert. raw sortiert die Preisänderung der ersten 15 Minuten. residual zieht hiervon BTC-Rendite mal Beta ab. Beta ist die Steigung mit Achsenabschnitt aus den vorherigen 288 Fünfminutenrenditen bis Stundenbeginn. Keine Daten nach Minute 15 für die Rangfolge. Bei Gleichstand entscheidet die Sortierung nach Symbol. Long die zwei höchsten, Short die zwei niedrigsten. Derselbe Korbansatz für beide BTC-Signalrichtungen. BTC selbst ist ein separates Vergleichskonto. Der Volumenfilter verwendet BTC-Umsatz, keine garantierte Altcoin-Liquidität.

## QT386–390 · Historische Ergebnisse

Jan–Nov 2026, 11 Monatserste. Je 1.000 USDT, 1 % gesamte Margin, 3×, 35 Minuten von Minute 20 bis 55. Keine reguläre Fundinggrenze im Zeitfenster. Je Seite 11 bp oder 22 bp für Gebühren und Slippage. Die Tabellenwerte sind Endstände bei fester Margin. Ausführungen zu modellierten Kerzeneröffnungen mit Markpreis-Stress. Die bekannte Markpreislücke im Juni betrifft keinen der verwendeten Monatsersten.

| Modell | 147 Fälle | 115 mit Volumenfilter | Alle bei 22 bp | Mit Filter bei 22 bp |
|---|---:|---:|---:|---:|
| BTC-Umkehr | 992,67 | 994,32 | 983,08 | 986,80 |
| Rohstärke | 989,87 | 992,09 | 980,31 | 984,58 |
| Bereinigte Stärke | 989,65 | 991,80 | 980,10 | 984,30 |

Der Filter reduziert die Zahl der Transaktionen. Die bereinigten Körbe verlieren mit Filter im Mittel 23,87 statt 23,58 Basispunkte je Nominal. Ohne Kosten beträgt der ungefilterte Mittelwert −1,58 bp. Berechnet als Mittel von (2 × r11 − r22) / 3 ohne Stressausfälle. Keine Optimierung der Haltedauer. Die zwölf Vergleiche sind voneinander abhängig.

## QT391–395 · Risiko

Gleiches Long- und Short-Nominal beseitigt die BTC-Abhängigkeit nicht vollständig. Das mittlere absolute geschätzte Portfoliobeta 2026 sinkt von 0,105 auf 0,100. Maximal verbleiben 0,390 beim bereinigten Korb. Gemeinsames Portfolio-Kelly über das Mittel aller vier gleich gewichteten Marginrenditen. Kein Kapitalübertrag zwischen den zwölf Modellkonten. Die bestehenden Paperbot-Konten bleiben unberührt.

2025 liefert 163 bzw. 106 zulässige Startfälle. Nur abgeschlossene zulässige Ereignisse werden fortgeschrieben, einschließlich ausgelassener. Ab 30 Körben und positivem Mittel gilt ein Viertel des empirischen Logoptimums mal n/(n+30), maximal 1 % Margin insgesamt. Die Mittel blieben vor jeder Entscheidung nichtpositiv.

## QT396–400 · Nachrechnung

Vom Stamm dieses PR mit Python 3.11+, NumPy, pandas, Git und tar. Die Einzelpositionen sind jahresweise gespeichert. Der letzte Schritt ist optional und benötigt curl, die öffentlichen Archive und res_ref.py von [Claude #3609](https://github.com/Achi1984/meridian/actions/runs/53177356856) im PYTHONPATH. Alle 1.860 Beta- und Residualpaare stimmten bis auf 1e-10 überein.

```sh
set -e
git fetch origin pull/3617/head
tmp=$(mktemp -d)
git archive 8fa89d7f089d6015eecd219cfe94f317951fb550 research/btc131-140 research/btc111-120 research/btc101-110 research/btc81-90 research/btc71-80 research/btc02-10 research/btc-lead | tar -x -C "$tmp"
cp -R research/qt261-280 research/qt381-400 "$tmp/research/"
cd "$tmp/research/qt381-400"
(cat legs2025.csv && tail -n +2 legs2026.csv) > legs.csv
python account400.py
python -m unittest
python -c 'from res_ref import residual; from strength400 import build; build(residual)'
```
