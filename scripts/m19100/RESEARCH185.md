# M19.181–185 · Regimewechsel und Rotation

**Entscheidung** M19.153 bleibt Referenz. Keine Freigabe. Die Rotation M19.183 verbessert das Ergebnis ohne die fünf besten Wochen gegenüber dem festen 50/50-Mix über den gesamten jüngeren Zeitraum. Im Einzellauf 2026 bleibt dieser Wert negativ. Die nachträglich aus M19.176 abgeleitete Bullenregel ist bereits von den beobachteten Ergebnissen beeinflusst.

[Vorabplan #2751](https://github.com/Achi1984/meridian/issues/2751) · [140 Läufe](scores185.csv) · [Prüfmatrix](gates185.csv) · [42 frühere Läufe](early185.csv)

## Vergleich bei doppelten Kosten

29.01.2024 bis einschließlich 20.12.2026. Je Konto 1.000 USDT, 14 Basispunkte je Seite inklusive modellierter Slippage plus Funding. Unveränderte Ausführung von M19.180, hier ohne Volatilitätsgrenze. Getrennte Kontoläufe für Teilperioden. Drawdown aus realisierten Verkäufen, offene Verluste können höher liegen. Wochen nach UTC-Verkauf, je Konto die fünf besten entfernt, ohne Neuberechnung der Positionsgrößen.

| Regel | Einstiege | Netto USDT | Ohne Top 5 | Drawdown | 2026 netto | 2026 ohne Top 5 |
|---|---:|---:|---:|---:|---:|---:|
| ALGO M19.153 | 78 | 767,67 | 118,44 | 8,49 % | 127,40 | −29,70 |
| Ausbruch M19.172 | 149 | 1.300,90 | −218,09 | 19,52 % | −108,44 | −346,23 |
| M19.181 nur Bulle | 66 | 1.579,96 | 61,17 | 16,99 % | 97,28 | zu wenig Wochen |
| 50/50 ALGO und Ausbruch | 227 | 1.037,16 | 298,92 | 13,45 % | 12,13 | −144,15 |
| 50/25/25 mit Seitwärtsstrategie | 336 | 760,81 | 300,64 | 8,95 % | 25,03 | −95,69 |
| M19.183 Rotation | 253 | 1.274,51 | 531,73 | 12,71 % | 84,59 | −83,55 |
| M19.184 Reserve | 177 | 819,90 | 212,18 | 9,55 % | 39,84 | −128,11 |

M19.181 enthält 2026 nur fünf Einstiege. M19.183 reserviert immer die Hälfte für ALGO, die übrige Hälfte für den Ausbruch bei Bulle, die Seitwärtsregel M19.180 bei Seitwärts und Cash bei Bär. Ohne Signal bleibt das Kapital frei. M19.184 hält den zweiten Anteil bei widersprüchlichen Phasen ebenfalls frei. Offene Positionen werden nicht umgeschichtet.

Alle 80 Kontrollläufe stimmen mit M19.180 überein. Mit Volatilitätsgrenze sinkt der Gesamtgewinn von M19.183 auf 489,99 USDT bei 10,33 % realisiertem Drawdown. Die sechs Prüfungen je Variante kombinieren 7 und 14 Basispunkte mit Gesamtlauf, 2024–25 und 2026. Es gelten weiterhin mindestens 90 % des Referenzgewinns, positiver Nettogewinn, kein höherer Drawdown, positiver und besserer Rest nach eigenen Top 5 sowie positiver Rest ohne die besten Wochen der Referenz. Keine Variante besteht alle sechs gegen beide ursprünglichen Konten ALGO und 50/50.

## M19.182 · Frühwarnung

Die letzten 7 bzw. 28 abgeschlossenen UTC-Tage liefern den M19.127-Score aus den gemittelten BTC- und ETH-Logrenditen. Je ununterbrochener Abweichung zwischen Bulle und Seitwärts zählt der erste Tag. Nur zur Diagnose prüfen wir, ob das 28-Tage-Signal binnen sieben Folgetagen die schnelle Phase erreicht. [Warnungen](warnings185.csv) von 2021 bis 20.12.2026 ergeben 26 von 79 bestätigten frühen Bullenmeldungen und 41 von 69 bestätigten Seitwärtsmeldungen. Überlappende Fenster, keine unabhängigen Versuche. Eine Bestätigung misst weder Kursrichtung noch Gewinn.

## Rekonstruktion bekannter Signale

[Kontrollversuch](mimic185.csv) an eigenen M19.172-Einstiegen. Zeitpunkt, Richtung, Marktuniversum und Auswahl nach relativem Ausbruch waren vorgegeben. Geprüft wurden ausschließlich 10, 20 und 40 Tage Rückblick. Einheitliche Aufwärmphase von 41 Tagen. 115 exakte Treffer 2024–25 und 33 im Jahr 2026 bei 20 Tagen. Bei 10 Tagen gab es 2026 zwei falsche Coins und elf zusätzliche Einstiege, bei 40 Tagen nur 18 exakte Treffer. Ein falscher Coin zählt sowohl als verpasstes als auch als zusätzlich vorhergesagtes Signal. Der bekannte Referenzcode war zugänglich. Dies prüft die Reproduktion der Signale. Ausstiege, Ausführungen und Profitabilität einer fremden Strategie bleiben offen.

## Reproduktion

Mit eingefrorenem M19.180-Datenverzeichnis und dessen Abhängigkeiten aus scripts/m19100 ausführen. Neue historische Daten aus den öffentlichen Binance-USD-M-Archiven, Prüfsummen vor Verarbeitung.

```sh
python acquire185.py /tmp
python -c 'import historical185 as h; h.acquire()'
python study185.py /tmp
python mimic185.py /tmp
python -m unittest test_*185.py
PYTHONPATH=../../research/m19185_claude python cross185.py
```

[Claude #2752](https://github.com/Achi1984/meridian/issues/2752) hatte den ALGO-Anteil in zwei Phasen anders ausgelegt. Nach [Präzisierung #2755](https://github.com/Achi1984/meridian/issues/2755) stimmen 18 von 18 Gewichtskombinationen überein. Der Vergleich prüft nur die Gewichte. Die Copilot-Zuweisung für #2753 scheiterte mit HTTP 403. Separate Codex-Arbeiten zu Frühwarnungen, historischen Daten und Signalvergleich.

## M19.185 · Früherer Marktzyklus

29.01.2022 bis Ende 2023, 14 Basispunkte je Seite plus Funding, ohne Volatilitätsgrenze. ALGO übernimmt die M19.167-Stichprobe mit 38 Rohsignalen und 34 belegten Positionen. 2021 fehlt die vollständige ALGO-Historie. Die fünf zusätzlichen Märkte verwenden hier Binance USD-M und im jüngeren Test OKX. Kalender- und Börseneffekt sind nicht trennbar. Die Kombination ist eine Modellrechnung ohne simulierte Transfers zwischen Börsen. Die fünf heute bekannten Märkte können zudem Überlebensverzerrung verursachen.

| Regel | Netto USDT | Ohne Top 5 | Realisierter Drawdown |
|---|---:|---:|---:|
| M19.153 | 100,38 | −223,74 | 12,92 % |
| 50/50 | −93,41 | −593,26 | 30,53 % |
| M19.181 | −167,63 | −726,13 | 41,62 % |
| M19.183 | −267,79 | −573,60 | 38,85 % |
| M19.184 | −224,53 | −516,18 | 38,35 % |

Die frühe Prüfung hat 350.400 Viertelstundenkerzen aus 240 Monatsarchiven für Kurse und Funding sowie zehn ergänzenden Tagesarchiven für SOL und XRP. Funding anhand veröffentlichter Zahlungen und des Kerzeneröffnungskurses als Näherung für den Markpreis. SOL wechselte das Abrechnungsintervall. Am 10.11.2022 um 04 UTC wurde nach vier Stunden ein Zweistundenintervall gemeldet. Keine Zahlung interpoliert. Die Phasen vor 2024 beruhen auf 74 weiteren BTC/ETH-Tageskerzenarchiven. Für die neueren Konten stimmen alle 1.057 Tagesphasen mit der eingefrorenen Reihe überein.

Die früheren Verluste sprechen gegen einen Einsatz der Rotation. Die Ergebnisse enthalten keine Daten aus 2027. Keine Änderung an Paperbots oder Produktionskonfiguration.
