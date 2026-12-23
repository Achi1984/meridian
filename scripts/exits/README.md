# Gewinnsicherung nach dem ersten Impuls

[Protokoll #2296](https://github.com/Achi1984/meridian/issues/2296) · [Einstiege #2295](https://github.com/Achi1984/meridian/tree/cbd2fdae6054273a68758211029649e72918d8be/scripts/flow) · [Alle Ergebnisse](summary.csv) · [Kursverläufe je Einstieg](paths.csv)

**Kein Ausstieg erfüllt die Hürde.** Historische Exploration mit bereits gesichteten Fällen. Kein unabhängiger Test, keine Änderung an Paper- oder Vorwärtskonten. Keine Summierung über Varianten oder Abschnitte.

ETH in Richtung des 15-Minuten-Impulses an CPI/NFP-Tagen, 2025 bis 29.11.2026, 28 Trades. Mittel je Trade in USDT bei 1.000 USDT Einsatz, DD als maximaler Rückgang der kumulierten abgeschlossenen Ergebnisse in USDT.

| Ausstieg | Netto | DD | Doppelt | Ohne fünf | Beides |
|---|---:|---:|---:|---:|---:|
| 4 Stunden | 7,09 | 80,77 | 5,09 | −0,98 | −2,98 |
| Hälfte nach 60 min bei Gewinn | 5,68 | 34,49 | 3,68 | 0,66 | −1,34 |
| Stopp auf Einstieg plus Kostenpuffer | 4,32 | 28,58 | 2,32 | −1,06 | −3,06 |
| Nachlaufender Stopp | 6,87 | 28,58 | 4,87 | 2,12 | 0,12 |

Der nachlaufende Stopp reduziert hier den DD, bleibt beim Netto hinter vier Stunden und verliert 2023–24 im Mittel 5,55 USDT. BTC Trend mit diesem Stopp 2025–26 netto +0,03 und kombiniert −5,30. ETH Trend 2025–26 erreichte im Mittel zwischenzeitlich +25,70 brutto, bei vier Stunden blieben +9,08 brutto. Die Differenz von 16,62 setzt Kenntnis des späteren Extremkurses voraus und ist keine realisierbare Gewinnprognose.

## Auswertung

- Dieselben 226 Fälle aus 216 Tagesfenstern je Markt und Datum wie bei Auswahl aus #2295. Trend folgt dem Impuls an Veröffentlichungstagen, fade handelt dagegen bei all3 (OI, Orderbuch, Funding) über alle Tage. Die Gruppen können überlappen. Geänderte Orderbuchbreite bei all3 und Datenlücken aus #2295 gelten weiter. Vierstundenfälle bestimmen auch die kurzen Stichproben.
- Einstieg 08:46 New York. Binance USD-M OHLC pro Minute, 15 Minuten Vorgeschichte, 240 Minuten und Folge-Open. MFE und MAE sind günstigste und ungünstigste Bruttobewegung bis Ende der 240. Kerze unabhängig vom Ausstieg. Giveback zieht den Bruttowert am Folge-Open vom MFE ab. Keine Ausführungsgarantie am Extrem.
- Feste Ausstiege zum Open nach 15, 60, 240 Minuten. Sonst maximal 240. Primär half entscheidet am Schluss der 60. Minute nach Basiskosten und verkauft bei positivem Netto die Hälfte zum nächsten Open. be ab 1 % günstiger Bewegung mit 20 bp Puffer, kein garantierter Kostenausgleich. trail ab 1 % mit 0,75 % Abstand zum besten Preis. atr ab Ende der ersten Minute mit dreifacher mittlerer True Range der letzten 14 abgeschlossenen Minuten vom besten Kurs. Stopps nur nachziehen, aktiv ab nächster Kerze, bei Lücke schlechteres Open. Bei half_be hat ein Stopp am Open Vorrang, danach gilt er für den Rest.
- Fixe 1.000 USDT ohne Wiederanlage. 5 bp Gebühr und 5 bp Spread/Slippage pro Seite auf Umsatz, Stress verdoppelt beide ohne Signaländerung. Funding aus #2295 auf die beim Abrechnungszeitpunkt noch offene Menge vor gleichzeitigen Ausstiegen. Fundingbetrag aus dem Journal auf acht Nachkommastellen gerundet. Keine Tick-Reihenfolge oder zusätzliche Ausführungslatenz modelliert.
- Netto und Stress jeweils als Mittel, total je Zeile, ex5 entfernt die fünf besten Trades separat je Kostenstufe. DD nach vollständigem Schließen, kein Intraday-DD. Hürde je Abschnitt mindestens je zehn Long und Short, kombiniert positiv, höheres Netto und höchstens gleicher DD wie 4h. Beide Abschnitte erforderlich. Null von 56 Alternativzeilen bestehen auch nur einen Abschnitt.

## Reproduktion im Studienordner

```sh
cat window*.jsonl > bars.jsonl
sha256sum -c inputs.sha256
python -m unittest discover -v
python report.py
sha256sum -c outputs.sha256
```

Optional in separater Kopie mit dem erzeugten ledger.csv von #2295 zuerst python prepare.py /pfad/zu/scripts/flow und python collect.py ausführen. [Archivabruf](https://github.com/Achi1984/meridian/actions/runs/51284938957). Die eingefrorenen Fenster reichen zur Offline-Reproduktion.
