# QT211–215 · Kosten und Kapitaleinsatz

[Auftrag #3533](https://github.com/Achi1984/meridian/issues/3533) · [ALGO 120](capital.csv) · [Historische Quotengrößen](capital_depth.csv) · [Gemeinsames Konto](capital_shared.csv)

**Ergebnis** · Beim BTC-Filter lag die Kostengrenze der historischen ALGO-120-Signale 2024 unter den angesetzten 7 Basispunkten je Seite. 2026 war die Marge größer. Eine allgemeingültige Kostenreserve lässt sich daraus nicht ableiten.

## QT211 und QT212 · Nettorechnung und Kostengrenze

Januar bis November je Jahr, Binance USD-M. [2024](../qt181-200/replay2024.csv) und [2026](../qt181-200/replay2026.csv) werden separat mit 1.000 USDT gestartet. Einstieg eine Minute nach geplantem Termin, 120 Minuten Haltedauer. Einfache Rendite vor Gebühren ist die Veränderung des Preises abzüglich des vorzeichenbehafteten Fundings je ALGO, geteilt durch den Kaufpreis. Die pauschalen Basispunkte einschließlich Schlupf belasten beide Umsätze. Der geringere Betrag aus Kontostand und 1.000 USDT bestimmt das Nominal. Diese Grenze erklärt Abweichungen zur vollständigen Wiederanlage in BTC31–40. Rückgänge messen die abgeschlossenen Trades.

| Zeitraum | Auswahl | Abschlüsse | Endwert 7 bp | Endwert 14 bp | Kostengrenze je Seite |
|---|---|---:|---:|---:|---:|
| 2024 | alle | 154 | 1.227,34 | 995,13 | 13,85 bp |
| 2024 | BTC aufwärts | 119 | 952,77 | 805,38 | 5,09 bp |
| 2026 | alle | 159 | 685,69 | 548,52 | bereits ohne Gebühren negativ |
| 2026 | BTC aufwärts | 62 | 1.168,60 | 1.077,83 | 19,64 bp |

QT212 berechnet bei festen Signalen per Bisektion die einheitlichen Kosten je Seite, bei denen genau 1.000 USDT verbleiben. Das Funding bleibt enthalten. Negative Ergebnisse bei null Gebühren lassen das Feld leer. Es handelt sich um eine rückblickende Belastbarkeitsrechnung. Es wurde kein Handelsparameter ausgewählt.

## QT213 · Kelly

Je Zeitabschnitt und Kostenfall getrennt. Sobald 30 strikt zuvor abgeschlossene Modellgeschäfte vorliegen, folgt die Größe aus einem Viertel der nichtnegativen empirischen Kelly-Quote, multipliziert mit n/(n+30). Bei nichtpositivem Mittelwert bleibt der Einsatz null. Die Quote multipliziert den begrenzten Nominalbetrag. Bei 7 bp und BTC-Freigabe wurden 2024 vier Geschäfte zugeteilt, Endwert 994,45 USDT. 2026 waren es 14, Endwert 1.023,74 USDT. Bei 14 bp setzte das Modell 2024 vollständig aus und endete 2026 bei 1.002,88 USDT. Ein variabler Einsatz ändert sich mit den Kosten. Deshalb wird für Kelly keine feste Kostengrenze ausgewiesen.

## QT214 · Sichtbare Menge

Die [acht Quotepaare](../qt181-200/quotes_book.csv) vom Januar 2024 erlauben eine Mengenprüfung. Am besten Briefkurs kaufen und am besten Geldkurs dieselbe Menge verkaufen erfordert ausreichendes Volumen an beiden Terminen. Der Kaufpreis mal der kleineren sichtbaren Menge ergibt das nominale Maximum vor Gebühren. Bei sieben Geschäften waren 1.000 USDT abgedeckt. Am 3. Januar um 13:15 UTC betrug der Grenzwert 381,37 USDT für den eine Minute später vorgesehenen Kauf. Der Restpreis bleibt unbekannt, beide Ergebnisfelder bleiben leer. Die Stichprobe belegt keine tatsächlichen Ausführungen. Ihre Kapazität lässt sich nicht auf 2026 übertragen.

## QT215 · Geteiltes Kapital

Kontrollsumme der [QT195-Zuteilungen](../qt181-200/risk195.md) für ALGO und ICP über 120 und 240 Minuten. Das größte gleichzeitig reservierte Nominal betrug 167,58 USDT. Beim gemeinsamen Limit von 25 % entspräche das für genau diese Buchung einem Kontostand von mindestens 670,33 USDT. Ein anderer Startbetrag verändert die Kelly-Beträge. Dieser rechnerische Quotient ist weder eine Empfehlung noch ein Nachweis einer Mindestkontogröße. Gebühren, Börsenlimits, Margin und laufende Verluste wären zusätzlich zu prüfen.

Reproduktion im Paket mit Python 3.11 und Standardbibliothek über `python capital.py` und `python -m unittest test_capital`. Sieben Eingabedateien sind durch SHA256 gebunden. Sechs Tests prüfen Kosten, Einsatzgrenze, Gewinnschwelle, Zeitfolge, fehlenden Preis und gemeinsame Reservierung.
