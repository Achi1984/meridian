# ME1 · Prüfung gegen „The Intramonth Momentum Cycle“ · Protokoll

Festgelegt am 31.12.2026 **vor** der ersten Berechnung dieser Prüfung. Auftrag von Christoph. Nur Forschung: keine Änderung an ME1, Workflows, Paperbots oder M19.183, keine Orders, keine Kosten.

## Vorwissen

Bekannt sind die ME1-Zahlen aus der [Vorabregistrierung](../MONTH-END-FLOW-V1-PREREGISTRATION.md), darunter die Abschwächung ab 04.2023. **SPY, IEF und TLT von 2002 bis 30.11.2026 sind Entwicklungsdaten von ME1 und kein unabhängiger Nachweis.** Das gilt auch für jeden Vergleich vor und nach den Reformen in diesem Zeitraum.

| Stichprobe | Zeitraum | Status |
|---|---|---|
| E · Entwicklung | 01.2003–11.2026, SPY/IEF/TLT | bereits verwendet, nicht unabhängig |
| V · Vorperiode | 01.1980–07.2002, Näherung aus French-Markt und FRED-Renditen | in den ME1-Unterlagen nicht als verwendet gefunden. Andere Instrumente, Harvey et al. beginnen 1997 |
| D · Dezember 2026 | 01.–30.12.2026 | ein unvollständiger Monat, nur Anzeige |
| S · Studie | Autorendatei 1980–2025, danach French-Dezile 01.–10.2026 | prüft die Studie, nicht ME1 |

## Regeln

Unverändert `build()`, `target()` und `book()` aus `scripts/backtest/month_end_flow.py`. Kein Parameter wird gesucht oder geändert. Keine Variante wird als neue Regel vorgeschlagen.

**Abwicklung:** T+3 bis Monat 08.2017, T+2 von 09.2017 bis 04.2024, T+1 ab 06.2024. Mai 2024 enthält beide Regime und entfällt im Vergleich, wie in der Studie. US-Staatsanleihen selbst wurden durchgehend T+1 abgewickelt, die Reform betrifft die ETF-Anteile und Aktien.

## Kosten

| | K0 registriert | K1 realistisch | K2 Stress, kleines Konto |
|---|---|---|---|
| Gebühr und Slippage je Seite, SPY / IEF / TLT | 1 / 1 / 2 bp | 1 / 2 / 2 bp | 2 / 4 / 4 bp |
| Leihe p.a., SPY / IEF | 0 | 0,30 % / 0,75 % | 0,60 % / 1,50 % |
| Finanzierung des Spreads p.a. auf das Gewicht | 0 | 1,0 % | T-Bill + 1,5 % (Short-Erlös unverzinst) |
| TLT-Kapital p.a. | 4 % fest | T-Bill 3M am Vortag | T-Bill + 1,5 % |

Leihe und Finanzierung nach Kalendertagen/365. K1 und K2 sind Annahmen, keine Brokerabrechnung. Heutige Sätze gelten rückwirkend und unterschätzen frühere Kosten.

## Auswertung

1. **ME1 je Regime**, Buch A und B, gesamt und je Baustein: Monate, Handelstage, Netto p.a. (Monatssumme × 12), t-Wert (Newey-West, 3 Lags), Profitfaktor auf Monats- und Tagesbasis, größter Rückgang täglich. Ergänzend beste 5 % der Monate entfernt.
2. **Reformtest:** Mittelwertdifferenz T+2 gegen T+3 und T+1 gegen T+2 (Welch), Block-Bootstrap, Placebo über alle möglichen Reformtermine. Kleinste mit 80 % Trennschärfe erkennbare Differenz angeben.
3. **Uhrzeitverschiebung:** Kontrast der Studie nachrechnen (τ−4 minus τ−3 bei T+1, τ−5 minus τ−4 bei T+2), gleiche Kontraste für SPY, TLT und SPY−IEF.
4. **Mechanismen getrennt:**
   - *Rebalancing:* ME1-Schwelle und ME1-Kalender einzeln. Falsifikation: Kalendersignal an zufälligen anderen Fünf-Tage-Fenstern des Monats.
   - *Liquiditätsdruck:* unbedingte Rendite von Markt und Verlierer-Dezil in [τ−9, τ−4] und [τ−3, τ], ohne 60/40-Signal.
   - *Residual Momentum:* 49 Branchen, FF3-Regression über 36 Monate, Summe der Residuen t−12 bis t−2 geteilt durch deren Streuung, je 5 Branchen long und short, monatlich. Nur Diagnose auf Branchenebene, keine Aktienebene und keine Handelsidee.
   - *Laufzeitverlängerung der Anleihe-Indizes:* TLT-Baustein getrennt.
   - Korrelationen und Regression der ME1-Bausteine auf Markt, Anleihe, Verlierer-Druck und beide Momentumreihen.
5. **Unabhängige Gegenrechnung:** zweite Umsetzung nur aus dem Regeltext, ohne Import des Botcodes. Toleranz 1e-9 je Tag. Datenabgleich SPY gegen French-Markt, IEF und TLT gegen FRED-Näherung.

## Entscheidungsregel

- **Verwerfen**, wenn Buch B unter K1 in E nicht positiv ist, oder beide Bausteine in V (Buch A, K0) negativ sind, oder Buch B unter K1 nach T+1 negativ **und** gegen T+2 signifikant schlechter ist (p < 0,05).
- **Überarbeiten** (nur als neue Version), wenn die Gegenrechnung einen Rechenfehler mit Einfluss auf das Ergebnis zeigt, oder K1 mehr als die Hälfte des K0-Ertrags von Buch B kostet, oder ein Baustein in Buch B unter K1 seit T+1 negativ ist **und** in E t < 1 hat.
- **Weiter beobachten** in allen anderen Fällen.

Abweichungen von diesem Protokoll werden im Bericht einzeln genannt.
