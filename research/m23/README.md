# M23.01–50 · Warum war die Rotation 2024 stärker?

**2024 gab es mehr Einstiege und mehr Ertrag pro Einstieg.** Die Trefferquote lag dagegen in allen drei jüngeren Jahrgängen um 60 %. Der Börsenvergleich erklärt den Abstand kaum. Die 24-Stunden-Regel bleibt die Kontrolle. Ein Teilverkauf mindert im jüngeren Fenster den Rückgang, kostet aber Ertrag. Keine neue Regel erfüllt die Vorprüfung. Die laufenden Konten bleiben unverändert und 2027 bleibt gesperrt.

[Vorabplan #3010](https://github.com/Achi1984/meridian/issues/3010) · [Jahre](annual.csv) · [Phasen und Märkte](parts.csv) · [Zerlegung](effects.csv) · [Handelsplätze](venue.md) · [Verlauf](curve.csv) · [Ausstiege](exits.csv) · [Robustheit](variants.csv)

## 01–10 · Frequenz, Phase und einzelne Gewinne

Die Untersuchung verwendet die Rotation aus [M22.151–200](../m22151/README.md). Je Position 100 USDT Nominalwert ohne Wiederanlage. Beträge in USDT nach modellierten Kosten von sieben Basispunkten je Seite und Funding. Die Zuordnung erfolgt nach Einstiegsjahr. 2024 beginnt am 29. Januar, 2026 endet am 30. November.

| OKX | Einstiege | Gewinnanteil | Netto | Je Einstieg | Ohne fünf beste Trades |
|---|---:|---:|---:|---:|---:|
| 2024 | 91 | 60,44 % | +154,58 | +1,70 | +54,73 |
| 2025 | 45 | 60,00 % | +38,34 | +0,85 | −6,41 |
| 2026 | 39 | 61,54 % | +9,65 | +0,25 | −17,92 |

Vom Vorsprung 2024 gegenüber 2025 entfallen 58,67 USDT auf die höhere Zahl der Einstiege und 57,58 USDT auf den höheren Durchschnittsertrag. Die symmetrische Zerlegung bewertet den Unterschied der Anzahlen mit dem Mittel beider Durchschnittserträge und die Ertragsdifferenz mit dem Mittel beider Anzahlen. Die Beträge sind getrennt gerundet. Bei identischen Kalendergrenzen vom 29. Januar bis 30. November ergeben sich +126,23, +34,83 und −3,51 USDT.

2024 erwirtschafteten die 43 Einstiege in Bullenphasen +134,03 USDT. In den 48 Seitwärtssignalen blieben +20,55 USDT. 2025 gab es 18 Bullensignale, 2026 nur fünf. 2024 trugen DOGE +52,10, ADA +48,93 und XRP +43,01 USDT bei. ETH verlor 10,84 USDT. Die Phasen- und Instrumentensummen zerlegen dieselben Geschäfte. Diese Beobachtungen rechtfertigen keinen rückwirkenden Ausschluss einzelner Märkte.

## 11–20 · Ausführung und Signalauswahl

2024 stimmen alle 91 Einstiege auf OKX und Binance in Markt und Zeitpunkt überein. Binance liefert bei gleichem Kostenansatz +155,23 USDT. Über das gesamte jüngere Fenster beträgt der simulierte Unterschied bei identischen 175 Aufträgen nur +0,39 USDT für Binance. Bei eigener Auswahl kommt Binance auf 174 Signale und insgesamt 1,77 USDT weniger als OKX. [Details zum Abgleich](venues.csv).

## 21–30 · Wann entstehen die Gewinne?

Die 175 jüngeren OKX-Signale werden an jedem Viertelstunden-Open bis zum Ende bewertet. Ausstiegskosten und bis dahin fälliges Funding sind enthalten. Hoch und Tief sind rückblickende Beschreibungen. Keiner der Ausstiege verwendet ein später bekanntes Extrem.

| Haltedauer | Netto gesamt | Anteil im Plus | Im Plus, nach 24 h nicht mehr | Noch nicht im Plus, nach 24 h positiv |
|---|---:|---:|---:|---:|
| 15 Minuten | −6,94 | 38,86 % | 21 | 59 |
| 1 Stunde | −0,16 | 46,29 % | 24 | 49 |
| 4 Stunden | +55,71 | 60,00 % | 33 | 34 |
| 12 Stunden | +97,59 | 61,14 % | 24 | 23 |
| 24 Stunden | +202,57 | 60,57 % | 0 | 0 |

## 31–40 · Gewinnsicherung

Ist der hypothetische Verkauf nach vier Stunden netto positiv, wird erst beim nächsten Viertelstunden-Open die Hälfte verkauft. Der Rest läuft bis Stunde 24. Bei den 105 betroffenen OKX-Positionen verbesserten sich 52 Ergebnisse um insgesamt 94,32 USDT. 53 verschlechterten sich um 101,55 USDT. 70 blieben unverändert.

| OKX 2024–26 | Netto | Größter Rückgang | Ohne fünf beste Trades | Ohne fünf beste tatsächliche Verkaufswochen |
|---|---:|---:|---:|---:|
| 24 Stunden | +202,57 | 3,51 % | +102,72 | +46,21 |
| 4 Stunden | +55,71 | 3,33 % | +13,42 | +3,02 |
| 12 Stunden | +97,59 | 2,37 % | +33,40 | +24,61 |
| Teilverkauf | +195,34 | 2,56 % | +117,47 | +58,72 |

Bei doppelten Kosten bleiben +172,02 USDT mit Teilverkauf und +177,91 USDT mit festem Ausstieg. Im früheren Binance-Fenster von Januar 2022 bis Dezember 2023 mindert der Teilverkauf bei einfachen Kosten den Verlust von 33,87 auf 16,80 USDT. Die Abhängigkeit vom Zeitraum bleibt bestehen.

## 41–50 · Positionsgröße und Prüfgrenzen

Das Volatilitätsziel beträgt 10 % pro Jahr. Wir verwenden die Stichprobenstreuung der letzten 20 einfachen Tagesrenditen aus 21 vollständig abgeschlossenen UTC-Tagen, annualisiert mit der Wurzel aus 365. Bei null Streuung bleibt das Kapital frei. Sonst entspricht der Anteil dem Ziel geteilt durch die Streuung, höchstens 100 %. Die mittlere eingesetzte Summe fällt auf OKX von 100 auf 16,42 USDT. So sinkt der Rückgang auf 0,75 %, der Gewinn auf 22,55 USDT. Mit zusätzlichem Teilverkauf ergeben sich 0,54 % und 22,57 USDT. Die geringere Kapitalbindung ist bei der Interpretation entscheidend.

Für den Rückgang verwenden wir 1.000 USDT Startkapital, einen Platz, kein Nachrücken, unverzinstes Restkapital und Viertelstundenbewertungen einschließlich Ausstiegsreserve. Erfasst sind keine Bewegungen zwischen den Bewertungen. Das Modell nimmt handelbare Eröffnungskurse an. Reale Ausführung und spezifische Kontogebühren sind nicht belegt.

Je fünf Änderungen werden gegen dieselbe 24-Stunden-Regel verglichen. Die gepaarten Differenzen verwenden die UTC-Woche des ursprünglichen Ausstiegs einschließlich leerer Wochen. 10.000 zyklische Vierwochenblöcke mit Startwert 2301 ergeben zweiseitige 99-%-Intervalle für den mittleren wöchentlichen Unterschied. Die Untergrenze muss positiv sein. Zusätzlich muss das Ergebnis ohne die fünf besten positiven Trades und getrennt ohne die fünf besten positiven Wochen positiv bleiben. Wir prüfen sowohl die gemeinsame Referenzwoche als auch die tatsächliche Verkaufswoche jeder Tranche. Keine Nachbesetzung oder Neugewichtung nach dem Abzug. Frühere Hürden bleiben bestehen.

Die Tabellen verwenden early für Binance 2022–23, OKX für die jüngere Referenz, reprice für dieselben Signale auf Binance und Binance für die dort neu berechneten Signale. Diese Reihen sind abhängig und stammen aus bekannten Entwicklungsdaten. Die Analyse betrifft nur die fünf Rotationsmärkte und enthält weder den separaten ALGO-Anteil noch die Dezember-Paperjournale.

## Reproduktion

Python mit NumPy und pandas. OLD bezeichnet die M19-Module, DATA das historische Archiv einschließlich der geprüften Binance-Monatsdateien und INPUT die unveränderte input.json aus #2934. Absolute Pfade exportieren und im Modulordner ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #3011](https://github.com/Achi1984/meridian/actions/runs/52125865621) liefert die unabhängige Zerlegung der 24 Jahresvergleiche. [Copilot #3013](https://github.com/Achi1984/meridian/pull/3013) rechnet die 1.342 Positionsgewichte einschließlich beider Kostenstufen nach. Die Prüfung umfasst 644 Ausgangsabrechnungen aus M22 und sechs Börsensummen.
