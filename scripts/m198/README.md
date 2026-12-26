# M19.69–78 · ALGO als eigenständiger Paperbot

**M19.64 für eine isolierte Beobachtung vormerken. Kein Start.** Das Modell lässt sich getrennt abrechnen. Sein Zusatzgewinn konzentriert sich auf wenige Verlängerungen. Historische Daten belegen keine rechtzeitige Belieferung eines laufenden Bots. Für einen späteren Vergleich sollte dieselbe Signalfolge parallel mit festem Vierstundenausstieg erfasst werden.

[Vorabplan #2641](https://github.com/Achi1984/meridian/issues/2641) · [Konten](accounts.csv) · [Jahre](annual.csv) · [Einzelentscheidungen](signals.csv) · [26 Verlängerungen](extensions.csv)

## M19.69–70 · Was die Verlängerung beiträgt

Dieselben 123 ALGO-Signale wie in [M19.64](../m197/README.md), 26.02.2022 bis einschließlich 20.12.2026 UTC. OKX-Einstieg fünf Minuten nach Signal. Regulärer Verkauf bei Signal +240 Minuten. Nur wenn der Schluss nach 240 Minuten über Einstieg und Schluss nach 210 Minuten liegt und die offene Kontraktmenge am Binance-Perpetual steigt, wird bis +480 gehalten. Die OI-Messungen liegen fünf Minuten vor den Entscheidungszeitpunkten. Jedes Konto startet mit 1.000 USDT, ein Platz, Nominal höchstens 1.000 und höchstens Kontostand. Modell wie beim Vorgänger mit nominalen Fundingterminen nach Einstieg bis einschließlich Ausstieg und 7 bzw. 14 Basispunkten je Seite inklusive Slippage. Eröffnungen mit Umsatz als Ausführung angenommen. Rückgang auf Minutenbasis.

| Regel | Verlängert | Netto 7 bp | Rückgang | 2026 | 14 bp | 14 bp ohne Top 5 Wochen |
|---|---:|---:|---:|---:|---:|---:|
| Fest 4 h | 0 | +650,83 | 17,15 % | +140,54 | +484,43 | −49,12 |
| Nur Kursbedingung | 46 | +938,28 | 14,36 % | −25,09 | +779,83 | +51,99 |
| M19.64 (oi) | 26 | +1.013,42 | 15,23 % | +105,05 | +854,95 | +168,15 |
| Zusätzlich Marktbreite (both) | 21 | +785,17 | 17,17 % | +138,04 | +617,28 | +71,52 |
| OI beschleunigt (accel) | 14 | +949,40 | 17,01 % | +118,32 | +788,89 | +56,08 |
| OI dreht nach oben (turn) | 3 | +628,29 | 17,15 % | +124,85 | +461,93 | −69,16 |
| Stündliche Kursprüfung (price_exit) | 26 | +1.050,22 | 16,40 % | +138,94 | +889,02 | +142,45 |
| Stündliche OI-Prüfung (oi_exit) | 26 | +953,15 | 15,52 % | +111,11 | +793,32 | +134,41 |

Alle Geldbeträge in USDT. Die zusätzlichen Regeln werden einzeln mit M19.64 kombiniert. no3 und no5w entfernen separat die besten drei positiven Trades oder fünf positiven ISO-Einstiegswochen ohne Neubelegung.

- Bei gleichen Einstiegen und Einsätzen verbesserten sich 14 der 26 Trades, 12 verschlechterten sich. Median +3,23 USDT, Summe +295,22. Die drei besten Verlängerungen lieferten 82,4 % davon. Ohne sie blieben +51,86. Das ganze Konto gewann gegenüber vier Stunden +362,59 einschließlich Belegung und veränderter Einsätze.
- Die Bedingung von mindestens drei steigenden Vergleichscoins unter ADA, ATOM, AVAX, DOT und SOL über vier Stunden schließt sechs der 26 ursprünglichen Verlängerungen aus. Darunter sind die stärksten zwei vom 29.11.2024 und 02.05.2022 mit +102,36 und +95,50 Zusatzgewinn. Auf identischen Positionen kostet die Bedingung 171,71 USDT, im neu belegten Konto 228,25. Dort wird ein anderes Signal verlängert.
- 2026 half die Verlängerung nur einmal bei sechs Versuchen. Der Median betrug −11,11 USDT, zusammen −35,49. Die 2026 positive Kontorendite stammt aus der Einstiegsstrategie. Die längere Haltedauer belastete das Ergebnis.

## M19.71–76 · Mechanismus und Übertragung

[Preis und OI](groups.csv) trennen steigende (+1) von unveränderten oder sinkenden Werten (−1). Bei Kursanstieg und OI-Zunahme legte der Kurs anschließend in 18 von 39 Fällen zu, bei Kursanstieg ohne OI-Zunahme in 16 von 35. Die medianen Folgerenditen waren −0,21 % bzw. −0,40 %. Das umfasst alle Rohsignale. OI misst offene Kontrakte. Weder Kapitalzufluss noch die Eindeckung von Shorts lässt sich daraus einzelnen Trades zuweisen.

[OI-Zeitreihen](OI.md). Beschleunigung verlangt einen stärkeren relativen OI-Anstieg im zweiten als im ersten Zweistundenabschnitt. Die Trendwende verlangt zunächst stagnierendes oder sinkendes OI und dann einen Anstieg über den Ausgangswert. Stündliche Prüfung nach 300, 360 und 420 Minuten. Die Kursvariante verkauft unter dem Einstieg oder bei einem Schluss höchstens auf Höhe des Schlusses vor 30 Minuten. Die OI-Variante verkauft beim ersten Rückgang zur Vorstunde. Auf den 26 identischen Positionen betrugen die Differenzen +36,73 bzw. −34,57 USDT. Der höhere Gesamtertrag der Kursvariante geht mit mehr Rückgang und weniger Reserve im kombinierten Stresstest einher.

[Vergleich mit 30 Märkten](transfer/README.md) und [Börsenabgleich](venues/README.md). Gate bestätigte die Binance-Entscheidung in 9 von 13 Fällen, bei erfüllter Kursbedingung in 3 von 5. Drei Bybit-Stichproben zeigten jeweils die Gegenrichtung. Kein stiller Wechsel der OI-Quelle.

## M19.77 · Zeitliche Kontrolle

[Jahresneustarts](walk.csv) mit 2022–23 als Vorlauf und unveränderten Regeln für 2024, 2025, 2026. train_end bezeichnet nur den vorherigen Kalenderabschnitt. Es wird nichts neu geschätzt. Jede Jahresrechnung beginnt mit 1.000 USDT und schließt mögliche jahresübergreifende Positionen aus. Die Daten waren bereits bekannt. Dies ist eine zeitlich getrennte Rekonstruktion, kein unabhängiger Vorwärtstest.

| Jahr | M19.64 netto | 14 bp | 14 bp ohne Top 3 Trades | 14 bp ohne Top 5 Wochen |
|---|---:|---:|---:|---:|
| 2024 | +372,74 | +337,45 | +27,83 | −165,68 |
| 2025 | +419,20 | +378,28 | +81,16 | +18,56 |
| 2026 bis 20.12. | +105,05 | +68,46 | −33,70 | −84,22 |

[Zufallskontrolle](random.csv) mit 10.000 Zuweisungen gleicher Anzahl je Jahr unter geeigneten Rohsignalen, Seed 2641, isoliert je 1.000 USDT. Bei OI unter den 49 preislich geeigneten Signalen erreichten 9,7 % mindestens denselben Zusatzgewinn. Die drei weiteren Filter nutzen die 28 OI-geeigneten Signale. Kein Filter erreicht selbst ohne Mehrfachkorrektur 5 %. Mehrere Tests und überlappende Ereignisse begrenzen die Aussagekraft.

## M19.78 · Technischer Stand

Der [Offline-Test](paper_check.py) spielt doppelte Signale durch, serialisiert pro Einstieg den Zustand und liest ihn wieder ein. Alle 112 Trades und der Endstand 2.013,42 stimmen mit der Kontorechnung überein. Veraltetes oder fehlendes OI verhindert die Verlängerung. Die Sperre schließt Einstiege aus, die bei maximaler Haltedauer bis 2027 reichen könnten. Kein Dienst, Konto, Scheduler oder Deployment wurde angelegt. Eine reale Wiederherstellung aus dauerhaftem Speicher, pünktliche Datenlieferung und Spreads sind offen. Die letzte hier geprüfte allgemeine Northflank-Meldung vom 26.12. um 19:48:51 Wien meldete 48 erfolgreiche Proben und einen Neustart in 24 Stunden. Sie bestätigt keinen Einzelbot.

[Claude #2642](https://github.com/Achi1984/meridian/issues/2642) stimmt bei 738 Exit-Entscheidungen überein. 5.808 Abrechnungen einschließlich überlappender Testläufe wurden gegen die unabhängige Referenz aus M19.58 geprüft. GitHub blockierte die Copilot-Zuweisung #2643 mit 403. Codex prüfte die Jahresgrenzen. 2027 bleibt gesperrt.

Reproduktion aus diesem Verzeichnis vor dem Wiener Jahreswechsel. Caches wie beim Vorgänger, scripts/m19_reference und scripts/m198_reference unter /tmp/ref. Die beiden Marktstudien enthalten eigene Anleitungen.

```sh
export PYTHONPATH=/tmp/ref
python -B oi8.py
python -B -m unittest -q
python -B -m unittest scripts.m198_reference.reference -q
python -B research.py /tmp/m198out
for f in signals extensions annual accounts groups walk random; do cmp "$f.csv" "/tmp/m198out/$f.csv" || exit 1; done
```
