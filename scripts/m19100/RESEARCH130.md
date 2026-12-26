# M19.126–130 · Wann hilft der Erholungsfilter?

**Entscheidung vom 26.12.2026** Die bisherige Paperlogik bleibt unverändert. 2026 war die Erholung innerhalb einer Bärenphase entscheidend für das gute Ergebnis. Genau diese Geschäfte verhindert ein reiner Wechsel auf Short. Das frühere Fenster zeigt das gegenteilige Verhalten. Keine Variante erfüllt den [Vorabplan](https://github.com/Achi1984/meridian/issues/2696) in allen Prüfzeiträumen.

[Marktphasen](PHASE130.md) · [Transfer](TRANSFER130.md) · [Konten](switch130.csv) · [Phasenbeiträge](segments130.csv) · [Einzelgeschäfte](recovery130.csv) · [Zerlegung](attribution130.csv)

## M19.126 · Woher der Unterschied kommt

Bei 14 Basispunkten je Seite erwirtschaftete Adaptive mit M19.123 im Teiljahr 2026 insgesamt +126,66 USDT. Sechs Einstiege in Bärenphasen lieferten +121,39 USDT oder 95,8 % des Nettoergebnisses. Fünf Einstiege in Seitwärtsphasen lieferten +5,28 USDT. Während einer Bullenphase kam kein Einstieg zustande.

| Einstiegsphase | 2024–25 Gewinne / Trades | Netto USDT | 2026 Gewinne / Trades | Netto USDT |
|---|---:|---:|---:|---:|
| Bär | 1 / 4 | −92,70 | 6 / 6 | +121,39 |
| Seitwärts | 7 / 12 | +135,16 | 2 / 5 | +5,28 |
| Bulle | 1 / 3 | −38,73 | 0 / 0 | 0,00 |

Je Zeitraum drei getrennte Bärenphasen mit mindestens einem Trade. Allein der Februar 2026 trug +80,51 USDT bei. Der Einstieg am 9. November und die Einstiege Ende November und Anfang Dezember zählen als zwei Phasen, weil der 10. November dazwischen anders klassifiziert wurde. Die sechs Gewinne sind deshalb keine sechs unabhängigen Bestätigungen.

Für die isolierte Zerlegung beträgt das Nominal jedes Trades 1.000 USDT. Beide Zeiträume sind auf 354 Tage normiert. Die Ergebnisse weichen durch diese Normierung und den Verzicht auf Kapitalfortschreibung und Rundung von der Kontorechnung ab. Pro Phase werden Tagesanteil, Trades pro Phasentag und mittleres Ergebnis je Trade multipliziert. Die Beiträge sind über alle sechs möglichen Reihenfolgen des Austauschs der drei Faktoren gemittelt.

- Im Bärenzustand stieg das mittlere Ergebnis je 1.000 USDT von −23,07 auf +20,27. Der Ergebniswechsel je Trade erklärt +173,31 USDT des Unterschieds. Der reine Anteil an Bärentagen trägt −5,32 bei, die Handelsfrequenz +0,12. Mehr Bärentage allein erklären den Erfolg somit nicht.
- In Seitwärtsphasen sank der Durchschnitt von +12,37 auf +1,06 USDT je Trade. Der Beitrag der veränderten Einzelrenditen beträgt −62,52 USDT.
- Für Bullenphasen fehlt 2026 die Vergleichsgruppe. Der Unterschied von +18,14 USDT bleibt unaufgeteilt. Die Zerlegung ist eine Beschreibung der bekannten Stichprobe und kein kausaler Nachweis.

## M19.127 und M19.128 · Erkennung und Übertragbarkeit

Jede Tagesentscheidung verwendet die letzten 28 abgeschlossenen UTC-Tage von BTC und ETH. Die Einstufung berücksichtigt Richtung und Schwankungen. Der Anteil der Bärentage stieg von 7,7 % im Jahr 2024 über 13,4 % im Jahr 2025 auf 31,4 % im Jahr 2026. Auf 17 Montage in Bärenphasen 2026 folgten im Mittel −4,18 % über sieben Tage. Die früheren Jahre erreichten +5,73 % und +0,01 % bei nur drei bzw. sieben Wochen. Die Folgewerte fließen nie in die Entscheidung ein.

Der Erholungsfilter wurde vor Belegung der Handelsplätze auf ADA, DOGE, ETH, SOL und XRP angewandt. Bei 14 Basispunkten verbesserte sich der Korb ab 2024 von −79,26 auf −47,71 USDT. Ohne die fünf besten Wochen blieben −114,03 USDT. Keine der 60 Filterprüfungen bestand.

## M19.129 und M19.130 · Portfolios

Alle Konten starten mit 1.000 USDT. Gezeigt werden 14 Basispunkte je Seite inklusive modellierter Slippage und zusätzlich Funding. Drawdowns berücksichtigen realisierte Kontostände und können offene Verluste unterschätzen. Der Rest entfernt nachträglich die fünf besten eigenen UTC-Verkaufswochen ohne Neuberechnung der Positionsgrößen.

| Regel | 2026 netto | 2026 Rest | 2026 Drawdown | 2024–26 netto | 2024–26 Rest |
|---|---:|---:|---:|---:|---:|
| Adaptive | +92,05 | −49,85 | 9,44 % | +716,19 | +60,02 |
| M19.123 Erholung | +126,66 | +12,97 | 0,99 % | +130,39 | −148,31 |
| M19.125 Adaptive und Short je 50 % | +109,30 | +4,79 | 2,79 % | +328,47 | +10,15 |
| Erholung und Short je 50 % | +126,61 | +15,71 | 1,79 % | +36,52 | −135,85 |
| M19.129 Richtungswechsel | +19,84 | −70,93 | 3,74 % | +440,83 | −137,41 |
| M19.130 dynamisch | +90,55 | −10,65 | 2,72 % | +290,53 | −132,48 |

M19.129 erlaubt jeweils eine Position. In Bullenphasen gilt Adaptive, seitwärts M19.123 und in Bärenphasen ausschließlich der Short M19.124. Der Short handelt den stärksten Vortagesgewinner der fünf Vergleichscoins nach mindestens 5 % Anstieg und einer nicht positiven letzten Vierstundenrendite für zwölf Stunden. M19.123 verlangt eine zuvor negative durchschnittliche 24-Stunden-Rendite von BTC und ETH und steigende Kurse beider Märkte in der letzten Stunde.

M19.130 erlaubt je einen Long und Short. Bei neuen Einstiegen gelten Long/Short-Budgets von 75/25 %, 50/50 % und 25/75 % für Bulle, Seitwärts und Bär. Nur im Bullenmarkt darf der Long ohne Erholungsfilter einsteigen. Alte Positionen behalten ihre Größe. Die Summe neu gebundener und bereits reservierter Beträge überschreitet beim Einstieg weder 1.000 USDT noch den realisierten Kontostand. Verkauf vor Neukauf. Der feinere ALGO-Takt und die historischen 15-Minuten-Opens des Shorts entsprechen M19.125.

Die ersten 28 Tage 2024 sind für sämtliche Modelle als Vorlauf ausgeschlossen. Der gemeinsame Zeitraum beginnt damit am 29.01.2024, anders als in M19.125. Das Archiv endet am 20.12.2026. Separate Kontostarts für 2024, 2025, 2026 und 2024–25. Die Kriterien gelten gleichzeitig für 2024–26, 2024–25 und 2026 mit 7 und 14 Basispunkten. Beide Reste nach Ausschluss eigener bzw. Basis-Spitzenwochen müssen positiv sein, der eigene Rest höher als bei der Basis, der Drawdown höchstens gleich und das Netto mindestens 90 % der Basis. Die Spalte passed bewertet nur eine Zeile. Die 2026-Daten waren bereits bekannt. 2027 bleibt gesperrt.

## Reproduktion

Python, NumPy und die unveränderten lokalen Archive aus M19.125. Alle sechs CSV-Ausgaben wurden reproduziert. 40 Kontrollkonten stimmten mit der früheren Simulation überein. Alle 60 Kapitalverläufe wurden gegen die Belegungsgrenzen geprüft. Die [Claude-Referenz](https://github.com/Achi1984/meridian/actions/runs/52010790987) bestätigt die Klassifikation an 1.057 historischen und 10.000 synthetischen Eingaben. Sie prüft keine Gewinnerwartung.

    python phase130.py /tmp > phase130.csv
    python transfer130.py /tmp
    python switch130.py /tmp
    python attribution130.py /tmp
    python reconcile130.py /tmp
    python -m unittest test_attribution130 test_phase130 test_switch130 test_transfer130
    PYTHONPATH=/path/research/m19130_claude python cross130.py
