# ME1 · Prüfung gegen „The Intramonth Momentum Cycle“ · Ergebnis

Stand 31.12.2026. Regeln, Kosten und Entscheidungsregel standen vor der ersten Berechnung im [Protokoll](PROTOCOL.md) (Commit e01ca68). ME1 blieb unverändert.

## Empfehlung: weiter beobachten, nur Paper

Die vorab festgelegten Bedingungen für „Verwerfen“ und „Überarbeiten“ sind nicht erfüllt. **Ein Nachweis für ME1 ist das nicht.** Buch B lag seit T+1 bei +5,5 % p.a. netto, statistisch nicht von null zu unterscheiden (t = 1,1). Der Rebalancing-Baustein verlor in der bisher nicht verwendeten Vorperiode 1980–2002 Geld. Die Studie stützt ME1 nicht direkt, weil sie Verlierer-Aktien untersucht und keine Anleihen oder 60/40-Umschichtungen.

## ME1 vor und nach den Reformen

**Alle Zahlen dieser Tabelle stammen aus Entwicklungsdaten und sind nicht unabhängig.** Buch B ist das umsetzbare Buch, Kosten K1. Netto p.a. = Monatssumme × 12.

| Buch B, K1 | Monate | Handelstage | Netto p.a. | t | Profitfaktor (Monat / Tag) | Max. Rückgang |
|---|---|---|---|---|---|---|
| T+3, 01.2003–08.2017 | 176 | 3.693 | +10,1 % | 3,7 | 2,48 / 1,28 | −14,7 % |
| T+2, 09.2017–04.2024 | 80 | 1.675 | +2,4 % | 0,9 | 1,24 / 1,06 | −16,2 % |
| T+1, 06.2024–11.2026 | 30 | 626 | +5,5 % | 1,1 | 1,86 / 1,18 | −8,4 % |
| Gesamt | 287 | 6.016 | +7,4 % | 3,8 | 1,96 / 1,20 | −16,2 % |

| Netto p.a. | T+3 | T+2 | T+1 | Gesamt | Gesamt: Profitfaktor (Monat) / Rückgang |
|---|---|---|---|---|---|
| Buch A, K1 | +13,7 % | +10,6 % | +3,9 % | +11,7 % | 2,72 / −11,1 % |
| Buch B, K0 (registriert) | +10,2 % | +2,8 % | +6,3 % | +7,7 % | 2,01 / −16,3 % |
| Buch B, K2 (Stress) | +7,3 % | −0,6 % | +2,1 % | +4,5 % | 1,50 / −23,6 % |
| Nur TLT, K1 | +4,4 % | +3,6 % | +3,6 % | +4,0 % | 1,70 / −17,2 % |
| Nur Rebalancing A, K1 | +9,4 % | +7,0 % | +0,4 % | +7,7 % | 2,63 / −9,2 % |
| Nur Rebalancing B, K1 | +5,7 % | −1,1 % | +2,0 % | +3,4 % | 1,54 / −24,1 % |

- **Ohne die besten 5 % der Monate** bleiben Buch B unter K1 +3,7 % p.a., seit T+1 +1,6 %.
- **2008** trug +49 % bei. Ohne dieses Jahr sinkt Buch B auf +5,6 % (t = 3,4), Rebalancing B auf +1,5 % (t = 1,3). Nachträgliche Prüfung.
- **2026 bis November:** Buch B −5,7 %. Dezember bis 30.12.: rund −0,9 %, unvollständig und nur zur Anzeige.
- **Abbruchgrenze:** Sie hängt an Buch A. Buch B überschritt im Backtest 15 % Rückgang, ohne dass ME1 gestoppt hätte.
- **Umsatz:** rund 89-mal das Kapital pro Jahr über beide Beine. Der Verzug bis zur nächsten Eröffnung kostet deutlich mehr als Gebühren und Leihe.

## Reformen T+2 und T+1

| Vergleich, K1 | Differenz p.a. | t | 95-%-Bereich | Mit 80 % Trennschärfe erkennbar |
|---|---|---|---|---|
| Buch B, T+1 gegen T+2 | +3,1 | 0,6 | −7,3 bis +14,0 | 15,7 |
| Buch B, T+2 gegen T+3 | −7,6 | −2,0 | −15,0 bis −0,5 | 10,7 |
| Rebalancing B, T+2 gegen T+3 | −6,8 | −2,3 | −13,4 bis −0,8 | 8,4 |
| TLT, T+1 gegen T+2 | 0,0 | 0,0 | −8,3 bis +8,3 | 12,1 |
| TLT, T+2 gegen T+3 | −0,8 | −0,3 | −5,9 bis +4,1 | 7,3 |

Angaben in Prozentpunkten. Der Rückgang ab 2017 ist **kein Beleg für die Reform**: 2008 liegt in der T+3-Phase, mehrere Vergleiche wurden gerechnet, und 10 % der 31 Placebo-Termine zeigen eine mindestens so große Verschlechterung. Für T+1 reicht die Stichprobe nicht. US-Staatsanleihen wurden schon vorher T+1 abgewickelt, deshalb ist beim TLT-Baustein auch kein direkter Reformeffekt zu erwarten.

**Uhrzeitverschiebung laut Studie:** Kontrast τ−4 minus τ−3, Verlierer gegen Markt, vor und nach T+1.

| Daten | Verschiebung | t | Monate nach Reform |
|---|---|---|---|
| Autorendatei bis 12.2025 (Studie: 85,93 bp, t = 2,55) | +85,9 bp | 2,5 | 19 |
| French-Dezile, gleicher Zeitraum | +80,8 bp | 2,6 | 19 |
| French-Dezile, nur 01.–10.2026, nach dem Studienzeitraum | +12,1 bp | 0,2 | 10 |
| French-Dezile, 06.2024–10.2026 | +57,1 bp | 1,9 | 29 |
| T+2 im Jahr 2017, Autorendatei (τ−5 minus τ−4) | +12,7 bp | 0,6 | 80 |

Die Studie ist rechnerisch bestätigt. Die zehn neuen Monate stützen die Verschiebung nicht, widerlegen sie bei dieser Streuung aber auch nicht. Auch die Autoren nennen den Effekt von 2017 klein und nicht signifikant. SPY, TLT und SPY−IEF zeigen keine gesicherte Verschiebung (|t| < 0,8).

## Drei Mechanismen, die nicht dasselbe sind

| Mechanismus | Wer handelt | Befund | Bezug zu ME1 |
|---|---|---|---|
| Rebalancing | Fonds mit fester Aktien-Anleihen-Quote | Kalendersignal wirkt nur in Fenstern am Monatsende: +62 bp je Monat brutto (t = 3,7), zehn frühere Fenster ab τ−4 ohne Effekt | Baustein 2 |
| Liquiditätsdruck | Fonds, die für Auszahlungen Verlierer verkaufen | Autorendatei: Momentum [τ−9, τ−4] +10,2 bp je Tag (t = 3,7), Rest +2,4. French-Daten seit T+1: −0,2 bp je Tag, nicht signifikant | keiner, ME1 handelt keine Einzelaktien |
| Residual Momentum | Unterreaktion auf eigene Nachrichten der Aktie (übliche Deutung) | US-Branchen 1980–10.2026: +61 bp je Monat (t = 3,5), davon 35 % im Fenster. Rohmomentum: +87 bp, davon 49 % | keiner |

- **Index-Rebalancing bei Aktien** ist noch ein eigener Fall. Laut Studie bleibt der Verlierer-Effekt auch außerhalb des S&P 500 bestehen. Für die Prüfung auf Aktienebene fehlt uns der CRSP-Zugang.
- **TLT-Baustein:** Er passt zur Laufzeitanpassung der Anleihe-Indizes, nicht zu den drei Mechanismen oben.
- **Statistisch getrennt:** Die Korrelation der ME1-Bausteine mit Verlierer-Druck und beiden Momentumreihen liegt zwischen −0,12 und +0,12.
- **Grenze:** Residual Momentum ist hier nur auf 49 Branchen gerechnet. Die Studie selbst testet es nicht. Es ist keine neue Handelsidee.

## Vorperiode 1980–2002

In den ME1-Unterlagen fand sich keine frühere Nutzung dieser Daten. Es sind Näherungen aus French-Markt und FRED-Renditen, Buch A, Kosten K0.

| | Monate | Tage | Netto p.a. | t | Profitfaktor (Monat) | Max. Rückgang |
|---|---|---|---|---|---|---|
| Rebalancing | 271 | 5.702 | −3,1 % | −2,8 | 0,61 | −59,7 % |
| davon 06.1995–07.2002 | 86 | 1.805 | −1,8 % | −0,8 | 0,80 | −27,3 % |
| TLT-Regel, K0 mit 4 % Zins | 271 | 5.702 | +2,2 % | 1,7 | 1,35 | −31,7 % |
| davon 06.1995–07.2002 | 86 | 1.805 | +4,0 % | 2,0 | 1,74 | −7,5 % |
| TLT-Regel, T-Bill als Zins (Zusatz) | 271 | 5.702 | +1,6 % | 1,2 | 1,24 | −36,7 % |
| davon 06.1995–07.2002 | 86 | 1.805 | +3,9 % | 2,0 | 1,70 | −7,5 % |

Die Näherung ist brauchbar: Von 04.2006 bis 12.2025 liefert sie +9,8 % statt +10,0 % für Rebalancing und +4,7 % statt +4,5 % für TLT, Tageskorrelation 0,95 und 0,96. Damals gab es weniger Fonds mit fester Quote und andere Aktien-Anleihen-Korrelationen. Der Verlust widerlegt die heutige These also nicht, eine unabhängige Bestätigung fehlt aber.

**Datenhinweis:** Das US-Finanzministerium setzte die 30-Jahres-Reihe von Februar 2002 bis Februar 2006 aus. Die geladene FRED-Datei enthält für diese Zeit trotzdem Tageswerte, deren Herkunft wir nicht geprüft haben. Betroffen ist nur die TLT-Näherung von Februar bis Juli 2002. Endet sie im Januar 2002, ergeben sich mit T-Bill +1,7 % statt +1,6 % p.a. (t = 1,3, 265 Monate, [supplement.txt](supplement.txt) Punkt 5). ME1 selbst nutzt diese Reihe nicht.

## Gegenrechnung

- `crosscheck.py` setzt ME1 allein aus dem Regeltext um und importiert weder Bot noch `audit.py`. An 6.037 Tagen beträgt die größte Abweichung je Tag 4e-16. Netto, Profitfaktor und Rückgang von Buch B unter K1 stimmen in allen Regimen überein.
- Die Umsetzung stammt ebenfalls von Claude und nutzt dieselben Yahoo-Kurse. Sie prüft die Rechnung, nicht die Datenquelle. SPY gegen French-Markt korreliert mit 0,99, IEF und TLT gegen FRED mit 0,96 und 0,95.

## Kosten und Annahmen

K1: 1 / 2 / 2 bp je Seite (SPY / IEF / TLT), Leihe 0,30 % / 0,75 % p.a., Finanzierung 1 % p.a., TLT-Kapital zum T-Bill. K2: doppelte Handels- und Leihkosten, Finanzierung und TLT-Kapital zu T-Bill + 1,5 %. Es sind Annahmen, keine Brokersätze. Steuern fehlen.

## Daten

| Quelle | Verwendung | Bis |
|---|---|---|
| Yahoo-Chartdaten (wie ME1) | SPY, IEF, TLT | 30.12.2026 |
| FRED | T-Bill 3M, 10 und 30 Jahre | 29.12.2026 |
| Kenneth French Data Library | Faktoren, Momentum-Dezile, 49 Branchen | 30.10.2026 |
| [momentum-replication](https://github.com/dannyboy990/momentum-replication) 6003c37 | aggregierte Tagesrenditen der Studie | 31.12.2025 |

Öffentlich und kostenlos, keine Rohdaten im Repo. Prüfsummen: [SHA256SUMS](SHA256SUMS). Alle Zahlen: [results.json](results.json), nachträgliche Prüfungen: [supplement.txt](supplement.txt).

## Abweichungen vom Protokoll

1. Das Kalendersignal wurde an 13 verschobenen Fenstern geprüft statt an zufälligen.
2. Nach dem Codex-Review wurde die TLT-Vorperiode zusätzlich bis Januar 2002 gerechnet (siehe Datenhinweis).
3. `supplement.py` entstand nach Sicht der ersten Ergebnisse: Güte der Näherung, Vorperiode je Teilsignal, verschobenes Studienfenster, Ergebnis ohne 2008. Keine der Ergänzungen ändert die Entscheidung.
4. Die TLT-Vorperiode wird zusätzlich mit T-Bill statt 4 % gerechnet, weil der Zins damals höher lag.

## Betrieb, nur beobachtet

Der ME1-Lauf am 31.12. um 01:25 UTC brach ab, weil Yahoo für SPY am 30.12. einen ungültigen Kurs lieferte. Der Ersatzlauf um 05:48 UTC gelang. Es ging keine Entscheidung verloren. Scheitern ab 04.01. beide Läufe eines Tages, geht ME1 auf null.

## Wann neu entscheiden

Die registrierten Termine 31.01.2028 und 31.01.2029 bleiben. Kein Echtgeld auf dieser Grundlage. Der Vorwärtstest ab 02.02.2027 ist die erste echte unabhängige Stichprobe für die unveränderten Regeln.

## Nachrechnen

```sh
# DATEN/d: y_SPY.json y_IEF.json y_TLT.json tb3.csv DGS10.csv DGS30.csv momentum_daily.dta
# DATEN/ff: entpackte French-Dateien
python3 audit.py DATEN/d OUT.json
python3 crosscheck.py DATEN/d OUT.json OUT_daily_K0.csv
python3 supplement.py DATEN/d OUT2.json
```
