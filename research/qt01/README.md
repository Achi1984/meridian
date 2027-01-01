# QT01 · Quant-Trader für die Offline-Forschung

Auftrag #3464. Erste Frage ist, ob RE134 bei vergleichbarer Schwankung nach Kosten mehr verdient als RE81. QT01 verarbeitet jeweils eine Zeitreihe und simuliert Käufe und Verkäufe. Es gibt keine Börsenanbindung, Schlüssel, Zeitpläne oder Eingriffe in laufende Konten.

## Direkt ausprobieren

Python 3.11 oder neuer, Standardbibliothek. In diesem Ordner ausführen.

```sh
python -m unittest
python demo.py
```

Die Demo verwendet künstliche Kurse und einen temporären Ordner. Sie schreibt 120 Tage, ergänzt 40 und wiederholt den zweiten Lauf. Erwartete neue Zeilen sind 120, 40, 0.

## Feste Regel aus SA11–18

- Start mit 1.000 USD. Am letzten Handelstag des Monats aus 64 abgeschlossenen Schlusskursen die letzten 63 einfachen Tagesrenditen bilden. Stichprobenstandardabweichung mal √252 ergibt die geschätzte jährliche Schwankung.
- Die Zielquote ist 5 % geteilt durch die Schwankung, höchstens 100 %. Bei null Schwankung gelten 100 %. Ohne ausreichende Historie bleibt das Geld unverzinst. Das Ziel ist keine Verlustgrenze.
- Nächste Sitzung zum Schlusskurs abrechnen. Stücke dürfen gebrochen sein. Keine Shorts und kein Hebel. Sei G die Differenz zwischen gewünschtem Positionswert vor Kosten und aktuellem Positionswert. Der Kauf- bzw. Verkaufswert ist G / (1 + Zielquote × Kostensatz × Vorzeichen(G)). Damit stimmt die Quote nach Kosten. 10 Basispunkte je Umsatz im Basisfall und 25 im Stressfall.
- Die Berechnung zum selben Abrechnungskurs setzt idealisierte Ausführung voraus. Keine Intraday-Quotes, Teilfüllungen, Steuern, Mindestgrößen oder Garantie eines Schlusskurses. RE134 und RE81 sind Modellvermögen mit internen Kosten. Die Software erzeugt keine Orders für deren einzelne Bestandteile.

## Eigene Fortschreibung

Eine Kalenderdatei enthält pro Zeile ein ISO-Datum ab dem ersten Kurstag bis mindestens zur nächsten Sitzung, ohne Kopfzeile. Die CSV hat die Kopfzeile `date,symbol,close,final`. Nur final=1, positive Kurse und genau ein Symbol. Beispiel mit eigenen Dateien und beispielhaften Daten für ein Instrument mit Handel Montag bis Freitag.

```sh
python trader.py calendar.txt bars.csv forward.sqlite --kind instrument --symbol ABC --cost base --freeze 2026-11-30 --as-of 2026-12-01
```

Kalender und letzter abgeschlossener Handelstag müssen unabhängig verifiziert werden. Fehlende Sitzungen im Kalender selbst bleiben sonst unerkannt. Das Programm prüft die Kurse gegen den eingegebenen Kalender und Stichtag. Kein 24/7-Kryptokalender. Bei Modellwerten ist --kind model anzugeben. --freeze bezeichnet den vorab festgelegten aktiven Schlussstand. Die Vorwärtsrendite und ihr maximaler Rückgang beginnen dort mit den vorhandenen Positionen. Ohne spätere Kurse bleiben beide leer. Ein lokales Journal allein belegt keine Vorabregistrierung.

Bei Updates vollständige Historie liefern und --as-of fortschreiben. Die Datenbank bindet Regelversion, Symbol, Art, Kosten, Stichtag und Schlussverkauf. Geänderte oder verkürzte Historie wird beim Abgleich zurückgewiesen. Das Journal enthält pro Tag den Kurs, das auslösende Datum, die Stückänderung, Gebühr, Bestand, Cash, Vermögen, Rückgang und die nächste Zielquote. Der JSON-Wert `null` im Feld next_weight bedeutet kein neues Signal, die Position bleibt bestehen. --liquidate ist für separate abgeschlossene historische Läufe vorgesehen und ersetzt das letzte Signal durch einen Verkauf.

## Historische Prüfung

Im Klon mit verfügbaren historischen Git-Objekten aus diesem Ordner ausführen.

```sh
git show ebcc356fabcc8023e0045d1e49bb78a7d7af654f:research/ts61/daily.csv.gz > daily.csv.gz
cp ../sa01-20/re_result.csv .
python benchmark.py
```

16/16 Modellpfade reproduzieren Zeitraum, Endwert, Zusatzkosten, Jahresrendite, maximalen Rückgang und Schwankung innerhalb 0,0000001. [Alle Ergebnisse](benchmark.csv). Die Sitzungsliste stammt hier aus dem eingefrorenen Datenbestand. Die Prüfung misst Rechentreue auf bekannter Historie. Unabhängige Vorwärtsdaten fehlen.

Im jüngeren Basisfall mit einer Sitzung Verzögerung bleiben von 1.000 USD bei RE134 1.553,25 USD gegenüber 1.486,44 USD bei RE81. Im Stressfall sinkt der Renditevorsprung von 0,71 auf 0,34 Prozentpunkte pro Jahr. Der Rückgang ist dann bei RE134 mit 8,15 % sogar größer als bei RE81 mit 8,00 %. Für die weitere Prüfung beide Regeln unverändert nebeneinander führen. Keine nachträgliche Auswahl des besten Laufs.

## Externe Gegenrechnung

Optionales crosscheck.py benötigt target.py aus Copilot #3467, Stand db4722349e5749ad4ebf5c8766bf8c8fdb973d15, und rebalance.py aus dem Claude-Lauf 53122460926, Artefakt 18394961879 mit SHA256 8226c314efddea3bbd27f5befaeea70fd9d99ca9b565bbafa6b9e34cfc385258. Mit den getrennten Ordnern auf PYTHONPATH ausführen. Artefakte können ablaufen.

```sh
PYTHONPATH=../qt01-copilot:../qt01-claude python crosscheck.py
```

1.080 Zielgewichte und 1.096 Abrechnungen einschließlich Schlussverkäufen stimmen überein. Copilot nutzt ebenfalls die Python-Standardabweichung. Claude löst die Abrechnung durch Bisektion. Die Gegenprüfungen bestätigen nur diese Rechenschritte.
