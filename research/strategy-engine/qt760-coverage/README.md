# QT/BTC · Vom Signal zur simulierten Ausführung

[Vorabplan #3969](https://github.com/Achi1984/meridian/issues/3969) · [Rotation #3946](https://github.com/Achi1984/meridian/issues/3946) · Position 4/7 am 02.01.2027

**Ergebnis.** Alle 126 Signale aus [BTC320](https://github.com/Achi1984/meridian/pull/3935) sind mit Symbol und UTC-Start eindeutig. In diesem Ausschnitt gibt es auch keine Kollision bei Verwendung der Uhrzeit samt Datum allein. Das ist keine Garantie für weitere Märkte. Für neue Daten den zusammengesetzten Schlüssel beibehalten und bei mehrdeutiger Historie abbrechen.

13 Signale ohne Referenzausführung und 30 Referenzausführungen im Vorlauf lassen 83 Ereignisse für [QT760](https://github.com/Achi1984/meridian/pull/3937). Der Vorlauf zählt nur Endzeiten strikt vor dem nächsten Start. Ein Ende liegt exakt auf dem nächsten Start. Alle 18 Kombinationen aus einfachen und doppelten Kosten, Kelly, Volatilität oder Minimum sowie 1, 5 oder 15 Sekunden enthalten dieselben 83 Ereignisse. 1.494 Zeilen ergeben keine 1.494 unabhängigen Beobachtungen.

| Fenster | Signale | Ohne Referenzfüllung | Vorlauf | Verbleibend | 1 s | 5 s | 15 s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Jan–Nov 2022–25 | 98 | 9 | 30 | 59 | 59 / 0 / 0 | 53 / 2 / 4 | 52 / 1 / 6 |
| Jan–Nov 2026, Auswahljahr | 28 | 4 | 0 | 24 | 24 / 0 / 0 | 23 / 0 / 1 | 21 / 0 / 3 |

Die letzten drei Spalten zeigen vollständig / teilweise / gar nicht gefüllt. Die sechs Kombinationen je Verzögerung stimmen für jedes Ereignis beim Füllstatus überein. Das sagt nichts über gleiche Mengen oder Erträge aus. Verzögerung bedeutet Aktivierung des bisherigen Limits im Modell. Keine Live-Ausführung, keine Änderung an Handelsregeln, keine Ergebnis- oder Risikorechnung. #3817 bleibt unberührt.

## Wiederholung

Python 3.12, nur Standardbibliothek. Die in sources.json verzeichneten Git-Objekte der PRs #3935 und #3937 müssen im Klon vorhanden sein. Alternativ die sechs Dateien unter den dortigen Kurzdateinamen im Unterordner input ablegen. Die Prüfsummen gelten für beide Wege.

```sh
python3 -m unittest -v
python3 check.py | cmp - result.json
```

Neun Tests inklusive SQL-Abgleich von 36 Teilgruppen, Wiederholung bytegleich. Eine Datenprüfung, keine neuen Handelsvarianten. Ein technischer Fehlversuch. Der erste Import behandelte QT680 irrtümlich als reine ALGO-Quelle und verfehlte 22 XRP-Shorts im Auswahljahr. Die korrigierte Zuordnung folgt inputs720.trades. Der Test test_xrp_2026 entzieht gezielt diese Zeilen und erwartet einen Abbruch. Die Originalstudie war von diesem Importfehler der Gegenrechnung nicht betroffen.

## Rückprüfung der Arbeitsweise

Bei verwandten Datenimporten vor der Berechnung die Abdeckung nach Quellstand, Symbol, Richtung und Jahr abgleichen. Prüfkriterium im nächsten passenden Lauf ist die Zahl unerklärter fehlender oder doppelter Schlüssel vor der Auswertung. Der Verlust aller 22 Zeilen wird hier erkannt. Übertragbarkeit noch offen. Nächste QT-Frage ist die Ausführbarkeit der verspäteten Limits mit zeitgleichen Orderbuchdaten. Ohne solche Daten keine Aussage über reale Ausführungen.
