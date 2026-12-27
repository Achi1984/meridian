# Vorabregeln und Reproduktion

[Auftrag und Vorabplan #2900](https://github.com/Achi1984/meridian/issues/2900) auf [GB01–15 #2899](https://github.com/Achi1984/meridian/pull/2899). Nur Forschung, keine Broker oder geplanten Aufgaben. 2027 ist gesperrt.

## GB16 bis GB19

Drei unabhängige November-Konten mit je 1.000 USDT, ein Platz, 1×. Binance USD-M, je 100 Coins nach Oktober-Umsatz in USDT, BTC ausgenommen. ETH ist gleichzeitig Vergleichsreihe und handelbar. Nur die drei Monate, keine durchgehende Kontokurve. Der November 2026 war bereits bekannt. Die heutige Archivliste und Typzuordnung sind kein historisches Börsenverzeichnis. Für 2024 und 2025 werden auch inzwischen entfernte Symbole mit Archiv ohne aktuelle Typangabe als mögliche Coins berücksichtigt. Keine Auffüllung fehlender Trades aus der Zukunft.

Short bei Minutenschluss unter dem Tief der vorigen 15 Minuten, mindestens 2,5× mittleres Volumen der vorigen 30 und BTC 15 Minuten nicht positiv. Erst mit verfügbarem Funding und Vorlauf. Marktorder zur nächsten Eröffnung. 1,8 % Ziel, 1,5 % Stop mit negativer Eröffnungslücke, Stop zuerst bei Konflikt. Am Fensterende Bewertung zum Schluss. Funding historisch, letzter Minutenschluss als Näherung für Markpreis. 8 bp pro Marktorderseite einschließlich Spread und Slippage. Weder Rundung noch Mindestmenge oder Buchkapazität simuliert. Rückgänge aus geschlossenen Trades. Keine Steuern.

GB18 sortiert aufsteigend nach 15-Minuten-Rendite abzüglich Mittel aus BTC und ETH. Bei Gleichstand alphabetisch. Die Benchmarks verschieben alle Werte einer Minute gleich. GB17 filtert zusätzlich auf strikte Schwäche gegenüber beiden. Alternative Sortierungen alphabetisch oder absteigender Umsatz des Vormonats. Ein Einstieg ist erst nach der Ausstiegsminute wieder möglich. GB19 zieht in jedem der 10.000 Pfade pro Monat bei freiem Platz gleichverteilt aus der aktuellen Minute und springt danach zur nächsten zulässigen Minute. Seed 1819 + Jahr. Quantile beschreiben die Streuung der Zuteilungen auf denselben Marktdaten.

Separat alle Minuten mit Konkurrenz, auch bei besetztem Konto. Vergleich des ausgewählten Nettotrades mit dem Mittel aller Signale derselben Minute, jeder Zeitstempel gleich gewichtet. Diese überlappenden Trades sind keine addierbare Kontorendite. days-Dateien enthalten je UTC-Tag die mittlere Abweichung als Dezimalrendite, Zeitindex in Unix-Tagen. Im Zusatzcheck daily_rank_bp stehen Tagesmittel in Basispunkten und deskriptive 2,5-/97,5-Prozent-Quantile aus 10.000 Ziehungen ganzer Tage mit Zurücklegen. Keine Korrektur für Abhängigkeit zwischen Tagen.

## GB20 bis GB23

Einzelkontrollen ohne Kombinationssuche. GB20 Long nach Schluss fünf Minuten später wieder mindestens auf dem gebrochenen Niveau, Einstieg eine weitere Minute später. GB21 Summe der letzten fünf Volumina vor dem Signal größer als die fünf davor. GB23 Käuferanteil über 50 % am Signal als Warnung, separater Ausschluss. Stopquoten aller Signale zur Diagnose, kein Nachweis echter Zwangsliquidationen.

GB22 Verkaufslimit am Signalschluss für eine Minute. Erste Transaktion muss tiefer liegen, Hoch strikt darüber. Sonst kein Fill und frühestens in der nächsten Minute erneute Auswahl. Kein Gewinnziel in der Fillminute, Stop gilt sofort. Modelliert 2 bp Einstieg und 8 bp Ausstieg. Gegencheck erste Order je aktivem UTC-Tag anhand öffentlicher Binance aggTrades. Zusatzindikator für Durchhandel ab 250 ms, mindestens 1.000 USDT aggressive Käufe über Limit bei tieferem Eröffnungspreis. Diese Stichprobe beeinflusst keine Auswahl. Ohne Warteschlangenposition und eigenes Orderprotokoll bleibt die echte Fillrate unbekannt.

stress-Dateien erhöhen Reibung und belastendes Funding, halten Gutschriften unverändert. Ohne fünf beste Ergebnisse wird auf demselben Pfad neu verzinst. Ohne stärksten Coin nach Summe der Nettorenditen wird neu vergeben.

## GB24 und GB25

Alle zwölf Regeln inklusive passiver Kontrolle aus [#2877](https://github.com/Achi1984/meridian/pull/2877), Basis und erste Ausführung. 24 Endwerte auf Cent-Toleranz kontrolliert. Trainingsdaten 2015–19, Diagnose 2020 bis November 2026, bereits erforscht. DSR-Näherung und Drift gemäß GB13–15 mit 41 bzw. 130 angenommenen unabhängigen Versuchen. Tagesrenditen ohne Autokorrelationskorrektur. Korrelation über 0,7 mit bereits ausgewählter Regel schließt weitere Regel aus. Keine Aktivierung.

## Ausführung

Python 3.12, numpy, pandas und curl. Im Ordner research/gb16_25 ausführen. Die drei coins-Dateien sind die eingefrorenen Eingaben. Optional universe.py für 2024/25 aus GB04 rank.json und exchangeInfo als info.json. Nur selbst erzeugte Pickle-Dateien verwenden.

```sh
python -m unittest -q test_gb18
python fetch.py
python digests.py
python replay.py 2024 2025 2026
python robust.py 2024 2025 2026
python summary.py
python tape.py 2024 2025 2026
```

Für die Portfoliodiagnose extended.py aus dem Verzeichnis research/re121130 des in der Datei genannten Stands mit denselben Eingaben wie prior.py in GB01–15 aufrufen. extended.csv hierher kopieren und python portfolio.py ausführen. Für cross.py zuerst die folgenden unabhängigen Referenzen auf PYTHONPATH bereitstellen.

- ref18.py aus [Claude #2901](https://github.com/Achi1984/meridian/blob/claude/auftrag-2901-52081884298/research/gb18_ref/pick.py)
- ref19.py aus [Copilot #2905](https://github.com/Achi1984/meridian/blob/a0a36e3585b8f842176a49f359c5002b37a0abd4/research/gb19_ref/replay.py)
- ref21.py aus [Copilot #2906](https://github.com/Achi1984/meridian/blob/67f6f389b30ab5604100c3987f134ea399fa148c/research/gb21_ref/volume.py)
