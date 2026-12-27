# M19.183 · Unabhängige Prüfung der Eingaben

**Gesperrt.** Mit dem privaten November-Auszug lassen sich Teilraster bestätigen. Das unveränderte historische Programm kann diesen Auszug allein nicht vollständig verarbeiten. Keine historische Strategie ausgeführt, keine Signale erzeugt, keine Freigabe.

Prüfung mit Python 3.11 oder neuer. NEU ist das entpackte private Archiv v2, CODE das Verzeichnis [scripts/m19100 am eingefrorenen Commit](https://github.com/Achi1984/meridian/tree/76be224287752ed6dc916646055039dbab9f281a/scripts/m19100). PINS bezeichnet [source_files.sha256](https://github.com/Achi1984/meridian/blob/3c02a6b783ea3094bce79799a5db1a4c63e44cff/docs/prereg-20261227/source_files.sha256). Bytegetreuer Export mit LF erforderlich.

```sh
python3 repro.py "$NEU" "$CODE" "$PINS"
```

Der Prüfer importiert keinen Meridian-Code. Er bindet Manifest und Quellliste an feste SHA-256-Werte, prüft 577 Extrakte und 50 Quelltexte und liest die Zeitachsen separat aus den Eingabedateien. Ein erfolgreicher Programmlauf bestätigt nur den dokumentierten Teilumfang.

| Prüfung UTC | Beobachtung |
|---|---|
| ADA, DOGE, ETH, SOL, XRP 2022–23 | Je 70.080 Viertelstunden lückenlos. Funding je 2.190 eindeutige Zeitstempel, SOL 2.265. Keine Aussage über die wirtschaftlich korrekte Zuordnung einzelner Zahlungen. |
| Dieselben fünf ab 01.01.2024 bis einschließlich 30.11.2026 | Je 102.240 Viertelstunden und 3.195 Funding-Zeitpunkte im exakten Raster |
| BTC und ETH 2022–23 | Je 730 vollständige Tageszeitstempel |
| ALGO | 118 Pfade mit je 721 Minutenwerten, davon 38 vor 2024. Zeitraster beweisen keine korrekte Signalauswahl. |

## Sperrgründe und erforderliche Belege

1. phase130.py Zeilen 13–14 und 36–45 sowie short125.py Zeilen 15–20 erwarten das Ende 21.12.2026 exklusiv. daily175.py Zeilen 50–70 erzwingt Raster und Originaldigest. Dem zulässigen Raster fehlen gegenüber dieser Annahme bewusst 20 Tage. Den Stichtag nicht verschieben. Separat geprüfte Anpassung der Kalendergrenzen und Datenbindung erforderlich.
2. phases185.py Zeilen 16–38 liest für BTC und ETH auch Dezember 2020 und das Jahr 2021. Diese 26 Archive fehlen dem Programmpfad. Teils reine Vorlaufabhängigkeit. early170.py Zeilen 98–109 ruft weeks.prepare auf, das über cadence.run und history.run die komplette alte Kohorte von 123 Zeitpunkten voraussetzt. Das Archiv enthält weder m198out/signals.csv und accounts.csv noch m198final/coverage.csv. study170.frozen benötigt Letztere. Keine fünf Pfade ergänzen, ohne die Stichtagszulässigkeit zu belegen.
3. study155.prepare lädt auch Vergleichsmärkte über transfer155.panel und confirmation155.enrich. Im Auszug fehlen m199transfer und vier Vergleichs-NPZ für ADA, DOGE, SOL und XRP. Für eine isolierte Prüfung den Verzicht auf fremde Vergleichszweige auf Gleichheit der M19.183-Logik prüfen. Die 50 Python-Dateien decken zusätzliche Referenzdateien wie baseline.json, frozen170.sha256 und scores180.csv nicht ab.
4. study185.py erzeugt im jüngeren Zeitraum sowohl limited=False als auch True. Vor Freigabe einzig die historisch auch früh verfügbare Fassung ohne Volatilitätslimit eindeutig bestätigen. study180.ledger begrenzt das verfügbare Kapital auf 1.000, reserviert Gebühren, rundet ALGO auf Zehnerlose und verarbeitet Ausstiege vor Einstiegen. Die Rotation startet laut daily175.trade um 00:15 UTC und endet 24 Stunden später. Ein Nachweis der damaligen Datenverfügbarkeit und ein unabhängiger Aufbau der ALGO-Kohorte aus Rohdaten fehlen. Für den passiven Vergleich müssen ETF- und USDT/USD-Datenquellen sowie Verfügbarkeitsregeln separat eingefroren werden.
5. history.guard sperrt zusätzlich anhand der Systemuhr. Keine Uhrumstellung und keine Deaktivierung. Ein künftiger Messpfad bedarf gesonderter Freigabe. Die unabhängige Übereinstimmung von Signalen, Aufträgen und Endwert ist offen.
