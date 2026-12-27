# M20.101–105 · Warum die Rotation weniger verdient

Der größte rechnerische Beitrag zum Rückgang stammt von kleineren Gewinnen je erfolgreichem Einstieg. Die Zahl der Einstiege sinkt ebenfalls. Die Trefferquote lag 2025 sogar knapp über der von 2024. Eine Ursache für die kleineren Kursgewinne lässt sich aus dieser Rechnung allein nicht ableiten.

## 101–102 · Vergleich der Einstiege

Isolierter Rotationsteil 183_half mit 500 USDT Anfangskapital einschließlich seiner eigenen ALGO-Positionen aus [#2944](https://github.com/Achi1984/meridian/pull/2944). Alle Werte in USDT nach modellierten Kosten und Funding. Der Vergleich mit derselben Saison umfasst jeweils Einstiege von Februar bis einschließlich November. 2024 hat einen zusätzlichen Schalttag.

| Bei 14 bp je Seite | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| Netto im gesamten verfügbaren Zeitraum | +418,69 | +175,64 | +27,26 |
| Netto Februar–November | +378,65 | +145,74 | +18,72 |
| Einstiege Februar–November | 96 | 65 | 52 |
| Trefferquote | 59,38 % | 60,00 % | 55,77 % |
| Ø Gewinn je Gewinner | +12,54 | +8,73 | +4,16 |
| Ø Verlust je Verlierer | −8,61 | −7,50 | −4,44 |
| Netto ohne fünf beste Einstiege | +139,82 | +28,16 | −42,10 |
| Ø Netto bei 100 USDT je Einstieg | +1,58 | +0,90 | +0,14 |

Nur die erste Zeile nutzt alle verfügbaren Einstiege ab 29.01.2024 bis 30.11.2026 UTC. Das Ausstiegsdatum darf eine Kalendergrenze überschreiten. Bei XRP vom 30.11.2024 liegt der Ausstieg am 01.12.2024, beim Einstieg vom 31.12.2024 am 01.01.2025. Wegen des Datenendes ist das für den 30.11.2026 nicht möglich. Die Ergebnisse sind Zurechnungen zu bestehenden Einstiegen ohne jährlichen Neustart des Kontos. Teilverkäufe bilden gemeinsam einen Trade.

## 103 · Ertragszerlegung

Bei 14 bp je Seite fällt das Netto der Februar–November-Einstiege von 2024 bis 2026 um 359,93 USDT. Das Brutto fällt von 457,98 auf 55,87 USDT, die Kosten sinken von 67,67 auf 36,40 USDT und die Funding-Belastung von 11,66 auf 0,75 USDT. Kosten und Funding mildern den absoluten Rückgang. Die Ausführungskosten binden 2026 allerdings rund 65 % des Bruttos, 2024 rund 15 %.

Die separate [Zerlegung](annual_effects.csv) bildet Netto als Anzahl × (Trefferquote × mittlerer Gewinn + Gegenquote × mittleres Ergebnis der Nichtgewinner) ab. Die Beiträge sind über alle 24 möglichen Ersetzungsreihenfolgen gemittelt. Kleinere Gewinne tragen −357,74 USDT bei, weniger Einstiege −91,38, die niedrigere Trefferquote −41,35 und kleinere Verluste +130,54. Diese Rechnung ist eine alternative Zerlegung derselben Differenz. Die Beiträge dürfen nicht nochmals mit den Kostenänderungen verrechnet werden.

## 104–105 · Konzentration und Größenkontrolle

[Einzelbeiträge](annual_coins.csv) für Februar–November bei 14 bp zeigen bei DOGE einen Rückgang von +155,35 auf +7,78 und bei ADA von +115,73 auf +3,18 USDT. Zusammen erklären sie rechnerisch rund 72 % des Rückgangs. Die Fallzahlen sinken von elf auf drei bzw. von 18 auf vier. Daraus folgt keine Coin-Auswahlregel.

Bei 7 bp je Seite sinkt das Netto im gleichen Saisonfenster von +412,75 über +168,66 auf +36,95 USDT. Auch hier ist 2026 ohne die fünf besten positiven Einstiege negativ (−25,69 USDT). Die [Gesamttabelle](annual.csv) entfernt die Gewinner je Gruppe ohne erneute Positionsberechnung. Bei per100 werden alle Zahlungsströme eines Einstiegs auf 100 USDT Nominal skaliert. Summen dieser Kontrolle stellen keine handelbare Kontorendite dar.

## Wiederholung

Python 3.11, nur Standardbibliothek. ENTRIES ist die unveränderte Ausgabedatei entries.csv aus trades81.py in #2944. Das Eingabearchiv wird über SHA-256 geprüft. OUT ist ein vorhandener Ausgabeordner.

```sh
python annual.py "$ENTRIES" "$OUT"
python -m unittest test_annual
```
