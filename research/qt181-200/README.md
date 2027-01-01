# QT181–200 · ALGO 120 innerhalb einer Minute erkennen und prüfen

[Vorabregeln #3526](https://github.com/Achi1984/meridian/issues/3526) · [Zeitvergleich BTC31–40 #3531](https://github.com/Achi1984/meridian/pull/3531). Ausschließlich lokale Forschung. Keine Börsenverbindung im Detektor, keine Aufträge oder Betriebsänderungen.

**Ergebnis** · Der neue Detektor reproduziert die historischen Ereignisse. Eine reale Ausführung innerhalb einer Minute ist offen. Der BTC-Filter hat in allen drei zusätzlichen Zeiträumen verloren. Keine Übernahme in die Paperkonten.

## QT181–185 · Erkennung und Zeitgrenzen

[detector.py](detector.py) verarbeitet der Reihe nach einzelne bestätigte Viertelstunden von ALGO und die BTC-Eröffnung um 00 Uhr UTC. Starttermin und alle Zeiten in UTC-Sekunden. Die letzten 20 BTC-Tageseröffnungen und 97 ALGO-Kerzen genügen als Speicher. Für die Vergleichsläufe beginnt die BTC-Folge am 11. November des Vorjahres und die ALGO-Folge am 1. Dezember. Kein Wechsel in den Handel vor dem 1. Januar.

Aufruf `python detector.py 1767225600 < events.jsonl` für einen lokalen Ereignisstrom ab dem Vorlauf zum 1. Januar 2026. Jede JSON-Zeile enthält entweder kind=btc mit t und price oder kind=close mit t für den Kerzenschluss, o, h, l, c, v und received für den Empfang. Bei identischem Zeitstempel zuerst den ALGO-Schluss verarbeiten. Im Normalfall folgt bis zum nächsten Schluss ein neues BTC-Ereignis, falls Mitternacht erreicht wurde. Doppelte oder fehlende Schritte sowie ein Empfang ab 60 Sekunden Verspätung brechen die Folge ab. Nach Abbruch ist die Historie erneut einzulesen. Der Detektor erwartet bereits endgültige Kerzen und prüft keine externen Zeitstempelquellen.

Der letzte strikte BTC-Ausbruch über oder unter die vorigen 20 Eröffnungen setzt die Richtung. Der ALGO-Detektor prüft die V12.61-Bedingungen, hält 120 Minuten Abstand auch bei abgelehnten Signalen und gibt Zeit, BTC-Zustand, Freigabe und geplanten Modelltermin aus. Die Simulation unterstellt sofortigen Empfang. Sie misst keine Transport- oder Orderlatenz.

## QT186–190 · Handelbare Kurse

[Geld, Brief und Mengen](quotes.md). Für sieben von acht Geschäften im Januar 2024 deckte die angezeigte Menge beide Seiten. Bei einer Teilmenge von sieben ergaben die letzten sichtbaren Quotes nach Modellkosten 28,42 USDT statt 31,40 USDT für Minutenpreise. Der fehlende Fall war im Minutenmodell negativ. Dieses Ergebnis darf daher weder auf den ganzen Monat noch auf 2026 hochgerechnet werden. [OKX-Quellenauszug](quotes_samples.json) aus [QT150](https://github.com/Achi1984/meridian/blob/30abe53133e63e56bb6deb5e15d66249464e9f17/research/qt141-160/evidence_inputs.json) separat, ohne Handelssignal.

## QT191–195 · Gemeinsame Grenzen

[Kontenvergleich](risk195.md). Bei 1.000 USDT Start führten 18 Zuteilungen zu 1.017,07 USDT. Sechs zeitgleiche Belegungen von ALGO entfielen. Mit doppelten Kosten blieben 1.002,88 USDT. Tages- und Drawdown-Grenzen griffen nur in synthetischen Tests. Die Rechnung ist keine Freigabe.

## QT196–200 · Kontrolllauf

[72 Monatsarchive](replay_pins.txt) · [2024](replay2024.csv) · [2026](replay2026.csv) · [Vergleich](replay.csv). ALGO-Viertelstunden aus Minuten neu gebildet. Jeweils Januar bis November einschließlich gemeinsamem Nachlaufkriterium von BTC20. Eine Minute nach Signal zum Minuten-Open einsteigen, nach 120 Minuten aussteigen. Vollständige Wiederanlage, Funding nach Einstieg bis einschließlich Ausstieg. Keine Schätzung eines Börsenfills.

| Zeitraum | Signale / freigegeben | Alle 7 bp | Mit Filter 7 bp | Mit Filter 14 bp |
|---|---:|---:|---:|---:|
| 2024 | 154 / 119 | +22,98 % | −4,88 % | −19,50 % |
| 2026 | 159 / 62 | −31,43 % | +16,91 % | +7,19 % |

`sh run.sh` im Verzeichnis research/qt181-200 mit Python ab 3.11, NumPy, pandas, curl. Die Archive werden lokal geladen und gegen Prüfsummen geprüft. 15 Tests. Ergebnisse gegen die vorherige Auswertung geprüft. Die bekannten Zeiträume liefern einen Implementierungsvergleich, keine unabhängigen Zukunftsdaten.

Optional `python check_refs.py` mit ../btc02-10 und den Referenzmodulen aus [Copilot #3530](https://github.com/Achi1984/meridian/pull/3530) bei 31115b449f934f61e6fa811d751ee26968fda7ce sowie [Claude #3529](https://github.com/Achi1984/meridian/actions/runs/53151949474) im PYTHONPATH. Zehn Referenztests bestanden. Alle 771 BTC-Zustände einschließlich Vorlauf, 313 ALGO-Signale und acht Endwerte stimmen überein.
