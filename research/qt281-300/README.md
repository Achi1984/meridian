# QT281–300 · Mehrwert der Positionsgröße

[Vorabauftrag #3562](https://github.com/Achi1984/meridian/issues/3562) · [Regeln QT281–297](wallet300.md) · [BTC81–90](https://github.com/Achi1984/meridian/pull/3566) · [Konten](summary.csv) · [Entscheidungen](tape.csv)

**Entscheidung** · Die sieben Kelly-Zuteilungen nach BTC-Bestätigung gewinnen zusammen 3,27 USDT bei 1.000 USDT Startkapital. Ein gleichmäßiger Einsatz mit derselben rückblickenden Durchschnittsquote erzielt 5,15 USDT. Das positive Ergebnis liefert damit keinen Beleg für einen Vorteil der Kelly-Gewichtung. Bei doppelten Kosten bleiben 0,08 USDT. Keine Aktivierung.

| Regel 2026 bis Ende November | Kelly-Zuteilungen | Kelly-Endstand | Konstant 1 % | Gleicher mittlerer Einsatz |
|---|---:|---:|---:|---:|
| 72 h ohne Filter | 0 | 1.000,00 | 1.008,88 | 1.000,00 |
| 72 h mit Bestätigung | 7 | 1.003,27 | 1.014,72 | 1.005,15 |
| Frühe Gewinnsicherung ohne Filter | 23 | 998,61 | 999,24 | 999,53 |

Alle Beträge in USDT. Modell mit 3×, 11 Basispunkten je Seite, isolierter Margin und historischen Fundingraten. Die 1-%-Konten nutzen deutlich mehr Kapital. Die mittlere Quote von 0,35 % bei Bestätigung stammt aus allen 20 zugelassenen Terminen einschließlich der Nullgewichte. Sie ist nur eine rückblickende Kontrolle.

## QT298–300 · Entscheidungskontrolle

Bei 37 auswertbaren Terminen lehnte die Bestätigung 17 ab. Für 11 weitere fehlten noch 30 abgeschlossene bestätigte Referenzen. Bei zwei war der Erfahrungswert nicht positiv. Die übrigen sieben erhielten eine Zuteilung. Long trug 1,99 USDT bei und Short 1,28 USDT. Das Protokoll weist auch verpasste Gewinne und vermiedene Verluste aus. Es trennt Filter und Größenentscheidung.

audit300.py rekonstruiert die 222 Entscheidungen aus sechs Vergleichskonten, prüft das Nominal und die tägliche Zuordnung über die vorgelagerte Kalenderkontrolle in wallet300.py und vergleicht die festen Konten mit BTC81–90. Grundlage sind 37 Ereignisse. Eine Übertragung auf reale Mindestgrößen und tatsächliche Ausführungsqualität bleibt offen.

### Reproduktion

Im vollständigen Checkout dieses Zweigs mit Python 3.11+, Git und tar. Die drei Tabellen stammen aus dem separat geprüften BTC-Zweig. Der folgende Ablauf verwendet dessen gespeicherte Ergebnisse in einem temporären Verzeichnis. Für den kompletten Datenlauf siehe [BTC81–90](https://github.com/Achi1984/meridian/pull/3566).

```sh
set -eu
git fetch origin pull/3566/head
tmp=$(mktemp -d)
git archive 376dcc86325781bd889f490c80c087fe669cebe3 research/btc81-90 | tar -x -C "$tmp"
cp -R research/qt261-280 research/qt281-300 "$tmp/research/"
cd "$tmp/research/qt281-300"
python -m unittest test_wallet300
python wallet300.py
python audit300.py
```

Sieben Tests. Die Referenz für den Ausstiegszeitpunkt wurde in BTC81–90 mit Claude geprüft, die Bestätigung mit Copilot. Die bestehende Kelly-Funktion bleibt unverändert.
