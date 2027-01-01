# QT166–170 · Wie belastbar ist die historische Orderbuchtiefe?

[Auftrag #3519](https://github.com/Achi1984/meridian/issues/3519) · [62 freigegebene Signale](../btc11-20/algo.csv) · [Einzelbelege](depth.csv) · [Archivprüfsummen und Verfügbarkeit](depth_sources.csv)

**Ergebnis** · Bei einer Minute Verzögerung haben 56 von 62 Geschäften für beide Seiten eine ältere, intern plausible Tiefenangabe mit mindestens 1.000 USDT am betreffenden Prozentniveau. Kein Geschäft hat hier einen Nachweis des exakten Spreads oder der tatsächlichen Ausführung. Alle Signale bleiben in der Renditeanalyse enthalten.

## QT166 und QT167 · Daten und Zeitfolge

Binance USD-M ALGOUSDT. Je Kauf und Verkauf wurde der letzte Snapshot desselben UTC-Tages strikt vor dem Modelltermin herangezogen. Kauf eine Minute nach Signal, Verkauf 120 Minuten später. Die zweite Rechnung mit null Verzögerung ist eine Kontrolle derselben Geschäfte. Die 45 relevanten Tage lieferten 44 geprüfte bookDepth-Dateien. Der 8. Oktober 2026 fehlt sowohl im Tagesabruf als auch beim Versuch eines Monatsabrufs. Für zwei Geschäfte fehlen damit jeweils beide Seiten. Kein Einsetzen älterer Tage.

| Bei einer Minute | Kauf | Verkauf |
|---|---:|---:|
| Vorheriger Snapshot | 60/62 | 60/62 |
| Medianalter in Sekunden | 29 | 29 |
| Größtes Alter in Sekunden | 30 | 88 |
| Auffällige Preisreihenfolge | 4 | 4 |
| Plausibel und mindestens 1.000 USDT | 56 | 56 |

Auch bei null Minuten sind je 56 Angaben plausibel und ausreichend hoch. Eine spätere Veröffentlichung der Daten ist möglich. Der Archivzeitstempel allein belegt keine rechtzeitige Zustellung.

## QT168 · Qualitätskontrolle

[Hinweis im Binance-Datenprojekt](https://github.com/binance/binance-public-data/issues/447). Untersucht wird jeweils nur das Niveau +1 für Käufe und −1 für Verkäufe. Die Interpretation als Prozentabstand zum Mittelpunkt, negative Seite als Kaufgebote und positive Seite als Verkaufsangebote, Zeitbasis UTC und Nominal in USDT sind die Annahmen der Auswertung. Keine Addition mehrerer Niveaus.

Das Verhältnis notional/depth ist ein rechnerischer Durchschnitt am jeweiligen Niveau. Bei vier Signalen am 5., 8. und 9. September liegt der Wert der negativen Seite über dem der positiven. Am 8. und 9. September zeigen jeweils alle 2.880 positiven 1-%-Beobachtungen genau 60 ALGO für 5,5596 USDT. Das ist ein Datenwarnsignal. Ob am Markt wirklich Liquidität fehlte, bleibt offen. Die Spalte inverted markiert diese Reihenfolge für beide Handelsseiten, at_least_1000 ist allein ein Größenvergleich.

## QT169 und QT170 · Nachweisgrenze

Am 1. Januar 2027 lieferten alle 45 angefragten bookTicker-Tagesarchive bei der HTTP-HEAD-Prüfung Status 404. Aus der aggregierten 1-%-Tiefe lässt sich weder der beste Geld- und Briefkurs noch die Preiswirkung einer 1.000-USDT-Order bei 7 oder 14 Basispunkten ableiten. Die 1.000 USDT sind eine einheitliche Prüfgröße. Der tatsächliche Verkaufswert kann davon abweichen. Die historische Beobachtung dient ausschließlich der Prüfung der Datenabdeckung.

Reproduktion im Paket mit Python 3.11+, pandas, NumPy und curl über `python -m unittest test_depth` und `python depth.py`. Der Abruf gleicht die 44 Archive mit Anbieter- und Projektprüfsummen ab. Die HTTP-Befunde sind eingefroren. Erneute Verfügbarkeitsabfrage bei Bedarf über `depth.ticker(day)` mit Datum im Format JJJJ-MM-TT.
