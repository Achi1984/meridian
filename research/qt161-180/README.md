# QT161–180 · ALGO 120 mit BTC-Filter unter Ausführungsverzug

[Festlegung #3519](https://github.com/Achi1984/meridian/issues/3519) · [Unveränderte Termine BTC20](../btc11-20/algo.csv) · [Zeitvergleich #3524](https://github.com/Achi1984/meridian/pull/3524)

**Entscheidung** · Keine Aktivierung. Im Schnelltest für Januar bis November 2026 kompensiert ein einziger Monat die übrigen Verluste. Im Vergleichszeitraum 2024 verschlechtert der Filter das Ergebnis. Die Preise sind historische Binance-USD-M-Minutenöffnungen. Ob eine Order zu diesen Preisen auf OKX ausgeführt worden wäre, bleibt offen.

## QT161–165 · Wie viel bleibt nach einer Minute?

Der letzte strikte BTC-Ausbruch über die vorigen 20 Tageseröffnungen lässt 62 von 159 ALGO-Signalen zu. Ausgelassene Termine bleiben frei. Die Uhr läuft ab dem geplanten Einstieg. Ein- und Ausstieg werden gemeinsam verschoben, Haltedauer 120 Minuten. Die Richtung ist bereits vorher festgelegt. Eine Minute ist der primäre Vergleich, die Zeile 0 reproduziert BTC20. [Gesamttabelle](speed.csv) und [Einzelgeschäfte bis fünf Minuten](fast.csv) sowie [ab zehn Minuten](slow.csv).

| Verzögerung | Rendite 7 bp | Rendite 14 bp | Rückgang 7 bp | Verlustserie 7 bp | Mit Nominalgrenze 7 bp | Kelly 7 bp |
|---|---:|---:|---:|---:|---:|---:|
| 0 min | +21,48 % | +11,38 % | 11,61 % | 4 | 1.206,40 | 1.030,81 |
| 1 min | +16,91 % | +7,19 % | 12,25 % | 4 | 1.168,60 | 1.023,74 |
| 5 min | +10,34 % | +1,16 % | 11,57 % | 4 | 1.110,00 | 1.009,74 |
| 10 min | +5,47 % | −3,31 % | 11,04 % | 4 | 1.065,83 | 998,55 |
| 15 min | +7,13 % | −1,79 % | 11,54 % | 6 | 1.083,51 | 1.006,57 |
| 30 min | −0,61 % | −8,88 % | 14,02 % | 9 | 999,26 | 994,48 |

Rendite und maximaler Rückgang mit vollständiger Wiederanlage, ohne Hebel, an abgeschlossenen Geschäften. Die letzten zwei Spalten zeigen Endvermögen bei 1.000 USDT Start und maximal 1.000 USDT je Einstieg. Kosten je Seite auf den jeweiligen Umsatz einschließlich modelliertem Schlupf. Funding nach Einstieg bis einschließlich Ausstieg mit dem jeweiligen Minuten-Open. Ungeschützte Marktorders können abweichende Preise erzielen.

## QT166–170 · Ausführung

[Orderbuchprüfung](depth.md). 56 von 62 Geschäften bei einer Minute haben beidseitig plausible ältere Tiefenangaben am untersuchten Prozentniveau. Vier haben widersprüchliche Angaben und zwei fehlen. Kein genauer Spread oder tatsächlicher Ausführungspreis belegt. Alle Geschäfte bleiben in der Renditerechnung.

## QT171–175 · Kelly

Je Zeitversatz, Filter und Kostenarm erst ab 30 strikt zuvor abgeschlossenen Geschäften. Viertel des empirischen Kelly-Optimums für die Nettoerträge, multipliziert mit n/(n+30). Bei negativer oder fehlender Historie null. Einsatz ist der Faktor mal dem kleineren Betrag aus 1.000 USDT und dem aktuellen Kapital. Die rückblickende Kontrolle nutzt einen konstanten Faktor mit demselben Mittelwert einschließlich Anlaufphase.

Bei einer Minute und 7 bp kamen 14 Einsätze zustande. Der maximale Rückgang betrug 1,13 %, der Endwert 1.023,74 USDT gegenüber 1.006,30 mit konstantem Faktor. Mit 14 bp blieben 1.002,88 gegenüber 1.002,10 USDT. Das reicht nicht für eine automatische Größensteuerung.

## QT176–180 · Robustheit

[Monatsauslassungen](omit.csv) halten den Zeitplan konstant. Ungefiltert bei einer Minute −31,43 %, gefiltert 28 Gewinne aus 62, September allein +22,22 %, ohne September −4,35 %. Ohne besten Einzeltrade +6,00 %, mit doppelten Kosten ohne besten Trade −2,68 %. Die Auslassungen prüfen Konzentration. Sie ändern die Regel nicht. Die 2024-Kontrolle in #3524 ergab bei einer Minute gefiltert −4,88 % gegenüber +22,98 % ungefiltert. Keine nachträgliche Auswahl eines Zeitversatzes.

## Reproduktion

Python 3.11+, pandas, NumPy, curl. Im Verzeichnis research/qt161-180 `sh run.sh`. Neun Tests. [22 Monatsarchive](minute_pins.txt) inklusive 480.960 Minuten und Fundingraten mit Prüfsummen, lokale Caches minutes/ und depth_data/. Preisabgleich für alle 159 Termine bei 0 und 30 Minuten und beiden Kostensätzen gegen BTC20.

Optional `python check_refs.py` mit ../btc-lead und beiden Referenzmodulen im PYTHONPATH. [Claude #3522](https://github.com/Achi1984/meridian/actions/runs/53148338801) und [Copilot #3523](https://github.com/Achi1984/meridian/pull/3523) bei 1589c3cf74551cb6cb9514ae62a598569e0e5afe. 16 Referenztests bestanden. 2.652 Größenfaktoren, 24 Kelly-Endwerte und 24 Verluststatistiken stimmen überein. Dieser Abgleich prüft die Rechenlogik.
