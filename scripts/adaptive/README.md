# ETH und BTC · variable Gewinnsicherung

[Vorabregeln #2298](https://github.com/Achi1984/meridian/issues/2298) · [Vergleich #2297](https://github.com/Achi1984/meridian/tree/e58122cc390297fb874d0b7dc8066c72356d7d10/scripts/exits) · [Alle 24 Ergebniszeilen](summary.csv)

**Kein Kandidat besteht beide Abschnitte.** Historische Exploration auf bekannten Einstiegen. Kein unabhängiger Nachweis und kein Paper- oder Vorwärtsergebnis.

ETH in Impulsrichtung an CPI/NFP-Tagen, 2025 bis 29.11.2026. 28 Fälle, 13 Long, 15 Short. Mittel je Trade in USDT bei 1.000 USDT Einsatz, DD als maximaler realisierter Rückgang in USDT.

| Ausstieg | Netto | DD | Doppelt | Ohne fünf | Beides |
|---|---:|---:|---:|---:|---:|
| Vier Stunden | 7,09 | 80,77 | 5,09 | −0,98 | −2,98 |
| 0,75 % nachlaufend | 6,87 | 28,58 | 4,87 | 2,12 | 0,12 |
| Dynamisch | 7,21 | 28,58 | 5,21 | 2,08 | 0,08 |

Nur diese dynamische Zeile besteht die Abschnittshürde. Gegenüber dem bisherigen Stopp 7 bessere, 6 schlechtere, 15 gleiche Ergebnisse. Nachträgliche Sensitivitätsprüfung der Differenz im selben Abschnitt: +9,38 USDT insgesamt, davon +10,27 am 05.06.2026. Der kleine Vorteil hängt an diesem Tag. 2023–24 mit 36 Fällen dynamisch −6,37 gegenüber −5,55 beim bisherigen Stopp und −5,36 bei vier Stunden. BTC Trend dynamisch im jüngeren Abschnitt −0,07. Keine Nachjustierung.

## Methode und Grenzen

- 226 Fälle aus 216 Tagesfenstern je Markt und Datum. Zehn überschneiden sich zwischen Trend und Gegenbewegung. Nicht addieren. Identische Eingaben wie #2297 mit denselben Einschränkungen (u.a. veränderte Orderbuchbreite beim all3-Filter). Trend folgt dem Impuls bei CPI/NFP, fade handelt dagegen mit allen drei Filtern über alle Tage. Einstieg 08:46 New York. Keine neuen Einstiege durch früheren Ausstieg.
- Minutenkerzen ab 65 Minuten vor Einstieg. Alle fünf Minuten vier Stimmen in der Reihenfolge Volumen, OI, Richtungseffizienz, Marktphase gemäß #2298. OI als Kontraktbestand, nicht als Dollarwert. Abfrage auf UTC-Fünfminutenraster mindestens fünf Minuten zurück, Vergleich exakt 15 Minuten davor. Historische Zeitstempel ohne Zustellgarantie. 11 von 7.026 Aktualisierungen mit fehlendem OI am 11.07.2024, jeweils Standardabstand. Keine fehlenden Minuten in der Auswahl. Die Stimmen im Journal enthalten auch Updates vor Aktivierung.
- Beide Stopps ab 1 % günstiger Bewegung. Dynamisch 0,50 % bei 0–1, 0,75 % bei 2, 1 % bei 3–4 Stimmen. Start und Datenlücke 0,75 %. Minutenweise vom besten Kurs, nie lockern. Wirksam ab Folgekerze, Lücke zum schlechteren Open. Maximal 240 Minuten. Keine Tick-Reihenfolge oder zusätzliche Latenz.
- Fix 1.000 USDT, keine Wiederanlage. Je Seite auf Umsatz 5 bp Gebühr und 5 bp Spread/Slippage. Historisches Funding wie #2297 bei noch offener Position vor zeitgleichem Ausstieg. Stress verdoppelt Ausführungskosten bei unverändertem Funding. Beste fünf je Kostenstufe separat entfernt. total gilt je Zeile, DD nur auf abgeschlossene Trades. Hürde je Abschnitt mindestens je zehn Long und Short, kombiniert positiv, höheres Netto und kein höherer DD als beide Referenzen. Beide Abschnitte erforderlich.

## Offline im Studienordner

```sh
cat part*.jsonl > data.jsonl
sha256sum -c inputs.sha256
python -m unittest discover -v
python study.py
sha256sum -c outputs.sha256
```

[Binance-Archivabruf](https://github.com/Achi1984/meridian/actions/runs/51288682390). Optional in separater Kopie mit python collect.py wiederholen. entries.csv unverändert aus #2297, controls.csv über python controls.py /pfad/zum/ledger.csv aus dessen Reproduktion. Die Rechnung prüft alle 452 Referenzfälle netto und unter Stress. Die CI hinterlegt ledger.csv mit den einzelnen Ausstiegen als Artefakt.
