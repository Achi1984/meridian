# RE76–80 · Risikovergleich, Cash und Gold

[Vorabplan #2820](https://github.com/Achi1984/meridian/issues/2820) · [128 Kontosimulationen](results.csv) · [Jahresgewichte](weights.csv) · [Rangliste](ranking.csv)

**Kein aktiver Ansatz besteht acht von acht Fällen.** Der interessanteste aktive Kandidat ist SPY mit verzinster Reserve (6/8). Beim schlechtesten Calmar über die vier Ausführungsszenarien je Zeitraum führt die passive Dreierkombination zweimal (0,754 und 0,607). Die Rangliste enthält auch Kontrollkonten. Für diese ist die Spalte passes ohne Aussage, da kein Mehrertrag gegen sich selbst möglich ist.

| Je 1.000 USD, Basiskosten | Gewinn 2015–19 USD | Rückgang % | Gewinn 2020–Nov. 2026 USD | Rückgang % | bestandene Fälle |
|---|---:|---:|---:|---:|---:|
| SPY RE77 |516,01|12,97|1195,18|19,23|6/8|
| SPY RE77 Referenz |417,13|16,39|1012,40|25,02|–|
| SPY, QQQ und GLD halten |709,33|14,95|1658,98|24,97|–|

- RE76 übernimmt die unveränderte Mischung aus Halten und 20/10-Ausbruch mit zwei getrennten Hälften. Bei SPY 5/8, QQQ 1/8. Die jährliche ETF-Quote der Vergleichskonten folgt dem Verhältnis der letzten 252 Brutto-Tagesvolatilitäten von Mischung und ETF, maximal 100 %. Vorlauf ab 2014 für das erste Jahr jeder Periode, dann Schattenkonto ab Periodenbeginn. Jeweils bis Vortag, ohne Zins oder Kosten. Erste Rendite nach Neustart ab Eröffnung. Das gleiche Zielrisiko garantiert keine gleiche realisierte Volatilität. Bei SPY RE77 spät 13,44 % gegen 14,48 %.
- RE77 verzinst freie USD in beiden Konten. Bei SPY spät 58,34 USD direkte Zinsen, mit Wiederanlage 70,85 USD mehr Gewinn als RE76. Gegen die ebenfalls verzinste Referenz verbleiben 182,78 USD Vorsprung. In beiden frühen Fällen mit doppelten Kosten scheitert ausschließlich der Abzug der fünf besten Verkaufswochen (−3,90 und −19,70 USD). QQQ 2/8.
- RE78 hält den halben Kern und investiert die zweite Hälfte nur bei aktivem Ausbruch und Schluss über SMA200. SPY 2/8, QQQ 1/8. Eigene Referenz wie RE77 mit dem jeweiligen Signal.
- RE79 teilt einmalig zu je einem Drittel auf SPY, QQQ und GLD auf. RE78 pro Teilkonto gegen Halten. 0/8. Spät 18,57 % statt 24,97 % Rückgang, aber 584,56 USD weniger Gewinn. Die sechs Teilpositionen kosten zusammen 108,31 USD Gebühren gegenüber 3,20 USD bei Halten.
- RE80 sortiert nach kleinstem Calmar (annualisierte geometrische Rendite geteilt durch maximalen Rückgang aus Tagesschlusswerten inklusive Start), dann kleinstem Gewinn. Ein aktiver Fall verlangt nach RE70 positiven Gewinn und Mehrertrag, keinen höheren Rückgang, strikt mehr als die Hälfte gewonnener überlappender Zwölfmonatsfenster und positives Netto nach getrenntem Abzug der fünf besten Verkaufs- bzw. Bewertungswochen. Feste USD-Beiträge, Zinsen zählen im Bewertungswert und bleiben beim Verkaufsabzug erhalten. Die Verkaufsprüfung ist für wenige Verkäufe besonders streng.

## Annahmen und Reproduktion

Basiskosten 0,03 % plus 0,35 USD je Order und separat das Doppelte. Signal zum Schluss, Handel zur nächsten bzw. übernächsten Eröffnung. Haltekern zur ersten Eröffnung, jährliche Risikoreferenz zur ersten Eröffnung des Jahres, Liquidation am letzten Schluss. Bruchteile, keine Kreditaufnahme, Steuern, Währungsumrechnung oder Zins-Mindestguthaben. Kurse wie RE56, bereinigte Eröffnung aus Eröffnung mal Verhältnis von bereinigtem zu unbereinigtem Schluss. [DGS3MO](https://fred.stlouisfed.org/series/DGS3MO) der Federal Reserve, Kopie 2013 bis November 2026, letzter verfügbarer Wert mit zwei Börsentagen Abstand, abzüglich 0,50 Prozentpunkten, mindestens null. ACT/365 auf den vorigen Cashbestand über die Kalendertage. Modellannahme ohne bestätigtes Brokerangebot. Wiederverwendete historische Daten, kein unabhängiger Zukunftstest.

Im Ordner research/re7680 mit Python 3.11+, pandas, numpy und pyarrow ausführen. Preise aus dem RE56-Snapshot übernehmen oder herunterladen. Die Prüfsummen werden vor dem Einlesen kontrolliert.

```sh
curl -fsSL https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/prices.parquet -o prices.parquet
python -m unittest -q test_experiment
python experiment.py
python phase_check.py
```

Der Lauf gleicht 16 Mischkonten mit RE70 ab. Die zusätzliche sequenzielle Rechnung prüft 20.994 Signalwerte inklusive Vorlauf. Optional für crosscheck.py die Module risk.py aus #2825 (7811598) und cash.py aus #2824 (3057bca) auf PYTHONPATH legen. 96 Gewichte und 251.412 Zinsberechnungen stimmten überein. Alle drei Ausgabedateien waren beim erneuten Lauf bytegleich.
