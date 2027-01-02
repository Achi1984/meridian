# NS01 · Abdeckung der UTC-Minuten am Binance-Spotmarkt

02.01.2027 · Vorab #3957, Regel #3953 / #3955 (5b58dc9), Protokoll #3946.
Eine Datenprüfung, Versuch 1 der Familie, null zusätzliche Handelsvarianten.
**Gesamtwertung gesperrt.** Kein Entfernen des Tages, kein Auffüllen, kein
Ersatzmarkt. Keine Rendite, kein Drawdown und keine Aussage über Profitabilität.

## Befund

| UTC | Minuten im Zeitraum | reguläre Minuten | vollständige Tage inkl. Folgeopen |
|---|---:|---:|---:|
| 2022–25 Entwicklung | 2.103.840 | 2.103.759 | 1.460 / 1.461 |
| 2026 bekannte Gegenprobe | 525.600 | 525.600 | 365 / 365 |

Das zusätzliche Open am 01.01.2027 um 00:00 ist vorhanden. Insgesamt
2.629.361 eindeutige Zeitstempel von 2.629.441, davon 2.629.360 mit regulärer
Schlusszeit. Am **24.03.2023** endet die 12:39-Kerze um 12:39:41,646 UTC,
danach fehlen 12:40 bis 13:59 einschließlich. 72 Kerzen ohne Trades am selben
Tag, einschließlich der verkürzten Minute. Diese 72 sind keine weiteren Lücken.
Auch wenn die vier Preiszeitpunkte der Regel vorliegen, verlangt #3953 den
vollen Tag. Die Abdeckungshypothese scheitert. Eine weitere Prüfung braucht
belegte Korrekturdaten oder eine neue Vorabregistrierung für unbenutzte Daten.

Der erste Prüflauf sperrte März wegen der Schlusszeit pauschal. Die Diagnose
lokalisiert jetzt fehlerhafte Minuten getrennt von fehlenden. Dezember 2026
war monatlich nicht verfügbar (HTTP 404), daher 31 Tagesarchive derselben
Quelle. Kein Regelwechsel. 59 Monatsarchive plus 32 Tagesarchive einschließlich
der letzten Mitternacht, jeweils ZIP und veröffentlichte SHA-256 geprüft.
[Monatsdatei März](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2023-03.zip)
und [Tagesdatei](https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1m/BTCUSDT-1m-2023-03-24.zip)
liefern bytegleiche CSV-Zeilen für den 24. März. Die zusätzliche Tagesdatei
ist nur ein Kontrollbeleg derselben Börse. Keine unabhängige Marktstichprobe.
[Binance-Format](https://github.com/binance/binance-public-data#spot) ab
01.01.2025 Mikrosekunden, vorher Millisekunden. Minutenopens belegen keine Fills.

## Herkunft und Abgrenzung

[Bitcoin intraday time series momentum](https://research.birmingham.ac.uk/en/publications/bitcoin-intraday-time-series-momentum/)
untersucht eine volumenbasierte Sitzung. Die positive Beziehung zwischen
erster und letzter halber Stunde belegt keinen Vorteil für feste UTC-Zeiten.
NS01 verwendet täglich BTCUSDT Spot, 00:30 über 00:00 als Long-Bedingung,
23:30 bis Folgetag 00:00, sonst Cash. Unverändert 1.000 USDT, 11 bzw. 33 bp
je Seite, Vergleich mit täglichem Einstieg und Cash. Keine Kostenrechnung hier.

Abgleich nach #3268 auf main f7c168e, docs/strategy-lab/trial-register.json
(leere attempts), historical-trial-ledger-20261015.json und
research/paper-inventory-2026-12-30/variants.csv. Ergänzend #3539
(88a18b8, ranking.csv, 314) und #2365 (61a3299, registry.csv, 85).
Suche nach 23:30, 00:30, Intraday Momentum, opening hour, first half hour
und BTC intraday in Registern bzw. offenen und geschlossenen PRs.
Uhrzeiten in Abschlussfeldern sind keine Einstiegsregeln. Nahe Treffer:

- #1499 untersucht unter anderem einen Eröffnungsausbruch.
- #1503 filtert Breakout-Retests mit der ersten positiven UTC-Stunde.
- #1508 prüft unter anderem BTC und ETH gemeinsam zur New Yorker Eröffnung,
  Einstieg 10 Uhr Ortszeit mit dynamischen Ausstiegen.

Keine identische Regel im geprüften Umfang gefunden. Die Register sind
unvollständig und überlappen. Ihre Zeilen sind keine addierbaren Versuche.

## Reproduktion im Modulordner

Einmalig öffentliche Archive in einen leeren Cache laden, danach offline
mit Python 3, Bash, unzip, awk, sha256sum und cmp. Nur die Auswertung und
Pins gehören ins Repository. Geänderte Quellen lassen den Vergleich scheitern.

    bash fetch.sh
    python3 -m unittest -v
    python3 audit.py > repeat.json
    cmp result.json repeat.json
    bash verify.sh

Acht Tests. Zweiter Lauf bytegleich. Die separate Shell-Rechnung prüft
Zeitsprünge und Zeilenzahl direkt aus den ZIPs und vergleicht den Störungstag
zwischen Tages- und Monatsdatei. Keine Zusammenführung mehrfacher Signale.
