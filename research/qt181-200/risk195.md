# QT191–195 · Vier Strategien im gemeinsamen Modellkonto

[Vorabregeln #3526](https://github.com/Achi1984/meridian/issues/3526) · [Ergebnisse](risk195.csv) · [Beiträge](risk_sleeves.csv) · [Entscheidungen 7 bp](risk_log7.csv) · [14 bp](risk_log14.csv)

**Ergebnis** · Von 313 BTC-Freigaben führten im Basisfall 18 zu einem Einsatz. Alle sechs zusätzlichen positiven ALGO-240-Größen kollidierten mit ALGO 120. Die Sperre der Doppelbelegung erklärte die Differenz im Endwert. Weder das gemeinsame Limit noch die Verlustbremsen griffen in diesen historischen Fällen ein. Deren Wirkung bleibt empirisch offen.

| Kosten je Seite | Konto | Trades | Ende in USDT | Größter Rückgang | Schlechtester UTC-Tag |
|---|---|---:|---:|---:|---:|
| 7 bp | Ohne Zusatzgrenzen | 24 | 1.011,82 | 2,24 % | −0,46 % |
| 7 bp | Gemeinsam begrenzt | 18 | 1.017,07 | 1,65 % | −0,46 % |
| 14 bp | Beide Fälle | 11 | 1.002,88 | 1,30 % | −0,28 % |

**QT191** · Jan.–Nov. 2026, [81 geprüfte USD-M-Monatsarchive](risk_pins.txt). ALGO und ICP je 120 und 240 Minuten. Das Signal beruht auf abgeschlossenen Viertelstunden. Die Zeitpunkte folgen BTC20 einschließlich der Randbedingung für 30 Minuten Nachlauf. Kein Nachrücken. Maßgeblich ist der letzte BTC-Ausbruch strikt vor Signalzeit. Von 313 freigegebenen Terminen entfallen 62 auf ALGO 120, 55 auf ALGO 240, 107 auf ICP 120 und 89 auf ICP 240. Ausführung modelliert eine Minute nach geplantem Einstieg und Ausstieg. Die 159 ALGO-120-Termine und BTC-Zustände sowie die Kontrollrenditen bei null und 30 Minuten wurden gegen BTC20 geprüft.

**QT192** · Pro Strategie und Kostenarm zählen alle freigegebenen, strikt vor dem Einstieg abgeschlossenen Modellgeschäfte einschließlich nicht zugeteilter Signale. Empirisches Viertel-Kelly ab 30 Beobachtungen, multipliziert mit n/(n+30). Von den 313 Terminen lagen 120 in der Anlaufphase. Bei 7 bp ergaben 169 weitere Termine eine Nullquote. Bei 14 bp waren es 182. Nur positive Vorschläge stehen in den Entscheidungsdateien.

**QT193** · Start mit 1.000 USDT, keine Hebelung. Die angefragte Quote gilt für das kleinere von 1.000 und dem vorliegenden Vermögen. Bei gleichzeitigem Einstieg zuerst ALGO, dann ICP, je Coin zuerst 120 Minuten. Fällige Positionen geben das Nominal zum geplanten Ausstieg frei. Die Zuteilung kennt nur Preise bis zur vorigen Minute. Das Vergleichskonto erlaubt Doppelbelegungen bis insgesamt 100 %. Das begrenzte Konto erlaubt eine Position je Coin und beschränkt die Summe der reservierten Einstiegsnominale bei Zuteilung auf 25 % des zuletzt bekannten Vermögens. Spätere Preisbewegungen lösen keine Zwangsverkäufe aus.

**QT194** · Jede Minute Bewertung zum Eröffnungspreis. Gebühren inklusive modelliertem Schlupf auf den jeweiligen Umsatz, Finanzierung nach Einstieg bis einschließlich Ausstieg am jeweiligen Minuten-Open. Nach 1 % Verlust gegenüber dem letzten Vermögensstand des Vortags sperrt das begrenzte Konto neue Einstiege für den verbleibenden UTC-Tag, nach 10 % Rückgang vom bisherigen Höchststand dauerhaft. Ausstiege bleiben möglich. Die Schwellen sind keine garantierten Verlustobergrenzen. Es fehlen tatsächliche Ausführungsbestätigungen.

**QT195** · Bei 7 bp betrug der Beitrag von ALGO 120 +23,69 USDT. Beide ICP-Strategien zusammen kosteten 6,62 USDT. Bei 14 bp verblieben nur ALGO-120-Einsätze. Die geringe Zahl der Zuteilungen und die schon untersuchte Historie begrenzen die Aussagekraft.

Im Verzeichnis research/qt181-200 mit Python, NumPy, pandas und curl reproduzieren. Die Rohdaten bleiben lokal im Verzeichnis data/.

```sh
export PYTHONPATH="../btc11-20:../btc02-10:../btc-lead:../qt161-180"
python -m unittest test_risk
python risk195.py
```
