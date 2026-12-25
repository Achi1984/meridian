# M16.01–02 · Gold: Aurum auf 16 Jahren echter Kurse und Bewertungsbogen

25.12.2026 · Lead Claude (Chat) · [Vorabplan #2522](https://github.com/Achi1984/meridian/issues/2522), veröffentlicht vor der Auswertung. Agent, Demo-Konto und Vorwärtstests unverändert.

**M16.01 · Kein dauerhafter Vorteil.** Von 2010 bis Oktober 2025 verdient die unveränderte Aurum-Regel nach Kosten nichts. Das vorab festgelegte Kriterium „widerlegt“ (Mittel null oder negativ) ist nur hauchdünn erfüllt und hängt an der geschätzten Finanzierung. Praktisch ist das Ergebnis null. Der starke Backtest stammt vollständig aus den 13 Monaten, in denen die Regel entwickelt wurde.

| XAU/USD, 40 % des Kontos je Trade | Trades | Ergebnis | Mittel je Trade | Profitfaktor | Rückgang |
|---|---:|---:|---:|---:|---:|
| **2010 bis 17.10.2025, unbenutzt** | 581 | **−0,3 %** | −0,001 R | 1,00 | 15,5 % |
| Stress: doppelter Spread, 1 bp Slippage | 601 | −16,9 % | −0,05 R | 0,91 | 22,7 % |
| Teilverkauf und Einstand sofort | 620 | −4,8 % | −0,01 R | 0,97 | 19,0 % |
| 18.10.2025 bis 13.11.2026, Entwicklung | 63 | +20,2 % | +0,53 R | 2,49 | 3,0 % |

Ergebnis als Summe in Prozent des Startkontos, 1 R = 1,5 % Kursbewegung = 0,6 % des Kontos. Intervall des Mittels im Prüfzeitraum: −0,08 bis +0,08 R (einseitig je 5 %).

- **Die Rechnung stimmt mit cubrik überein:** +20,2 % gegen +20,5 % im bekannten cubrik-Backtest über fast denselben Zeitraum. Die Signale stimmen in zwei Stichproben zu je 500 Stunden bis auf zwei überein.
- **Teilzeiträume:** 2010–14 −7,2 %, 2015–19 −4,9 %, 2020–10/2025 +11,8 %. Long +15,6 %, Short −15,9 %. Keine Einzelgruppe ist belegt.
- **Schwankung erklärt es nicht.** Frühere Vermutung: Die Regel verdient bei unruhigem Gold. In 113 Trades bei mindestens 20 % Jahresschwankung kamen −3,6 % heraus.
- **Nachträglich betrachtet, ohne Entscheidungskraft:** Kein einziges Fenster aus 63 aufeinanderfolgenden Trades erreichte in 16 Jahren +20 %. Das beste kam auf +11,0 %.

Kosten vor Finanzierung: +10,7 %. Die geschätzte Übernachtfinanzierung zieht 11,0 % ab. **Auch ohne sie** läge das Mittel nur bei rund 0,03 R je Trade.

[Alle Werte](results.csv) · [Trades](trades.csv)

## M16.02 · Zwischenstand für den 02.01.2027
Stand 25.12.2026, wird am 02.01. mit demselben Skript aktualisiert.

| | Wert |
|---|---|
| Geschlossene Trades | **1** (zwei Teilverkäufe) |
| Gebucht | +1.547,81 USD virtuell |
| In R | +0,26, mit geschätzter Finanzierung +0,27 |
| Auf heutige Größe (40.000 USD) umgerechnet | rund +159 USD |
| Abbruchregel −3.000 USD | nicht erreicht |
| Profitfaktor ab 30 Trades | es fehlen 29 |

1. **Der Gewinn wirkt zehnmal zu groß.** Die Position hatte 400.948 USD Nominal. Beim Stopp hätte das rund 6.014 USD gekostet, also 6 % statt der geplanten 0,6 % des Kontos. Seit M13.01 (23.12.) ist die Größe auf 40.000 USD begrenzt.
2. **Ein Signal fehlt.** Am 14.12.2026 um 05:00 UTC verlangte die Regel einen Short. Er ist weder in der Handelshistorie noch bei den anderen Gold-Agents zu finden. Er hätte rund +0,21 R gebracht. Die Ursache ist **nicht belegt**. Möglich sind die damals offene Position des Full-Risk-Agents oder zu wenig freie Margin. Die Läufe von damals sind nicht mehr abrufbar.
3. **Der Trade vom 21.12. folgt der Regel:** Einstieg, 30 % Teilverkauf, Einstand und Ausstieg passen.
4. **Spread ist schon enthalten.** Das Demo-Konto füllt zum Geld- und Briefkurs mit 2,3 bp Spread. Die Schätzung in M15.93 (1.148 bis 1.468 USD) zog ihn doppelt ab. Offen sind nur Provision und Übernachtfinanzierung.
5. **Die Abbruchgrenze passt nicht mehr zur Größe.** −3.000 USD waren als rund fünf volle Stopps gedacht. Bei der alten Größe wäre das nur ein halber Stopp gewesen, seit dem 23.12. sind es wieder rund fünf. Vorschlag: zusätzlich −5 R führen. Entscheidung bei Christoph.
6. **Am 15.02. ist keine Entscheidung über 30 Trades möglich.** Bei drei bis fünf Trades im Monat sind 30 Trades erst etwa Sommer bis Herbst 2027 erreicht.

## Empfehlung
- Aurum **nicht verkaufen und nicht mit echtem Geld handeln**. Der Backtest darf nicht ohne das 16-Jahres-Ergebnis gezeigt werden.
- Keine weiteren Filter oder Varianten auf denselben Daten.
- Den Demo-Agent weiterlaufen lassen oder pausieren entscheidet Christoph. Der Vorwärtstest kann die 16 Jahre nicht widerlegen, solange nur wenige Trades vorliegen.

## Codex-Prüfung und Korrekturen
Die erste Fassung wies −2,9 % aus. Umgesetzt mit Tests:
1. Der verkaufte 30-%-Teil zahlt keine weitere Nachtfinanzierung. Das hob das Hauptergebnis auf −0,3 %.
2. Im Nebenfall greift ein neuer Einstandsstopp noch in derselben Stunde, wenn der Schlusskurs dahinter liegt.
3. Der Bewertungsbogen zählt Positionen mit offenem Rest nicht als fertigen Trade.

Kriterien und Regeln blieben unverändert. Die Korrekturen hat Codex nicht erneut geprüft.

## Daten und Grenzen
- HistData.com, Minutenkerzen auf Geldkurs, zu Stunden zusammengefasst. Nachtrag im Plan vor der Rechnung, weil Dukascopy den Abruf drosselte.
- Fester Spread von 2,3 bp. Der historische Spread war zeitweise höher, das würde das Ergebnis verschlechtern.
- Die Zeitangaben der Quelle liegen in der europäischen Sommerzeit eine Stunde daneben. Die Korrektur änderte das Hauptergebnis um weniger als 0,1 Prozentpunkte.
- Ab 13.11.2026 liefert die Quelle keine Kurse. 2023 fehlen Stunden.
- Die Finanzierung ist aus groben Leitzinsen geschätzt, der Wert für 2026 ist angenommen.
- 12/2021 bis 10/2025 war aus dem PAXG-Test teilweise bekannt.

    python fetch01.py xau1h.csv.gz
    python run01.py xau1h.csv.gz
    python sheet02.py demo_trades.csv KERZEN.csv
    python -m unittest test01
