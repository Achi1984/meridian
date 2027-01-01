# QT261–280 · Welche Entscheidungen hätte Kelly getroffen?

[Auftrag #3555](https://github.com/Achi1984/meridian/issues/3555) · [BTC71–80 #3559](https://github.com/Achi1984/meridian/pull/3559) · [QT261–275 Rechenweg](wallet.md) · [18 Vergleichskonten](accounts.csv)

**Entscheidung** · Kein Einsatz für den primären Nachzüglerkorb mit 3×. Im Jahr 2026 war die bisherige mittlere Nettorendite dieses Korbs vor jedem der 37 auswertbaren Ereignisse nichtpositiv. Das simulierte Konto blieb bei 1.000 USDT. Die feste 1-%-Variante endete bei 999,48 USDT. Die Differenz von 0,52 USDT belegt keinen wirtschaftlichen Vorteil. Bei den stärkeren Coins hätte dieselbe Zurückhaltung einen Gewinn von 8,88 USDT verpasst.

## QT276–279 · Gegenrechnung

17 der 18 getrennten Konten blieben in Cash. Nur der stärkere Korb mit 10× und 11 bp je Seite erhielt am 4. und 11. September 2026 kleine Modellzuteilungen. Beide waren negativ, zusammen rund −0,71 USDT. [Beide Zuteilungen](taken.csv) zeigen die gesamte Margin je Korb. Die drei Einzelaufträge wären sehr klein gewesen. Ob die Mindestmengen eingehalten worden wären, ist offen.

reconcile.py prüft die zeitliche Zuordnung aller 666 Entscheidungen gegen das Ereignisprotokoll, die Kontoänderungen und den Abgleich aller 18 festen Vergleichsrechnungen. 37 Ereignisse werden wiederverwendet, die 666 Zeilen sind keine unabhängigen Chancen. Das vollständige lokale tape.csv enthält auch die verpassten Gewinner und vermiedenen Verluste. Die rückblickende mittlere Einsatzquote ist eine Kontrolle.

### Reproduktion

Im vollständigen Checkout dieses Zweigs, im Wurzelverzeichnis. Der BTC-Zweig enthält die Datenvorbereitung. Bei getrennten PRs werden für die Auswertung nur dessen Forschungsordner in ein temporäres Verzeichnis entpackt. Python 3.11+, pandas, NumPy, curl, Git und tar.

```sh
set -eu
git fetch origin pull/3559/head
tmp=$(mktemp -d)
git archive 1cf1cb09cdd3376702e9e958473108f5c8a81f0c research/btc71-80 research/btc02-10 research/btc-lead | tar -x -C "$tmp"
cp -R research/qt261-280 "$tmp/research/"
cd "$tmp/research"
sh btc71-80/run.sh
cd qt261-280
python -m unittest test_wallet
python reconcile.py
```

Sieben lokale Tests. Mit kelly_ref.py aus [Claude #3556](https://github.com/Achi1984/meridian/actions/runs/53163587697) im PYTHONPATH prüft `python check_kelly.py` zusätzlich 1.000 künstliche Stichproben und alle 666 historischen Gewichtungen. Alle stimmten innerhalb der Rechentoleranz überein.

## QT280 · Prüfung des SoftArox-Posts

Die drei eingereichten Screenshots nennen 127,40 USD Start und 4.911,28 USD Ende. Die Differenz von 4.783,88 USD und das gerundete 38,6-Fache stimmen rechnerisch. Die sieben einzeln bezifferten Trades ergeben zusammen 4.132,58 USD. 651,30 USD bleiben durch diese Aufzählung ungeklärt. Der sichtbare Zwischenstand um 715 USD belegt keinen Endstand. Weitere Geschäfte sind denkbar. Ohne vollständigen Kontoauszug, Zeitstempel, Handelsplatz, tatsächliche Ausführungen, Gebühren, Finanzierung und Zahlungsflüsse ist der Verlauf nicht verifizierbar.

Die Bezugsgröße des Stopps von 2,5 % ist entscheidend. Bei einem linearen Kontrakt bewegt ein Kursverlust von 2,5 % gegen die Position bei 40× rechnerisch 100 % der anfänglichen isolierten Margin vor Kosten. Bei einem Zielverlust von 2,5 % der Margin entspräche das nur 0,0625 % Kursbewegung. Eine [Stop-Order](https://www.finra.org/sites/default/files/notice_other_file_ref/Regulatory-Notice-16-19.pdf) garantiert keinen Ausführungskurs. Das konkrete Produkt ist unbekannt. Die acht Rollen und der Kontostand im Bild belegen keine autonom ausgeführten Orders.

Übernommen wurden die getrennte Größenentscheidung, das Protokoll und die Gegenrechnung für abgelehnte Signale. Keine externe Einzahlung, kein 15–40×-Betrieb, kein Zugriff auf Handelskonten. Die Filterwirkung muss sich an sämtlichen Entscheidungen messen lassen.
