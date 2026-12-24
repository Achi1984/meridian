# M14.100 · Rückblick auf M14.01–95

**Kein zusätzlicher Vorwärtstest aus den ersten 95 Arbeitspaketen.** Die Simulationen zeigen, wie stark die Positionsgröße den Rückgang vom Kontohöchststand beeinflusst. Der Vorteil eines bestimmten Einstiegstags bleibt offen. Tag 30 wurde nach Sichtung mehrerer Altersgruppen ausgewählt. Die erneute Untersuchung derselben Tage dient der Fehlersuche und dem Vergleich, eine zeitlich unabhängige Bestätigung steht aus.

Dokumentenprüfung der historischen Forschungsberichte bis einschließlich November 2026. Keine neuen Modellläufe für diesen Rückblick, keine Prüfung des laufenden Betriebs. 2027 bleibt gesperrt. Alle Beträge in USDT.

## Welche Befunde tragen die Entscheidung?

| M14 | Beobachtung | Konsequenz |
|---|---|---|
| [01–10](../m14/README.md) | Die D7-Zusatzsignale scheiterten im Kostenstress. Die [Paperdiagnose](../m1410/README.md) verglich identische Einstiege, die Stichproben waren klein und korreliert. | Historische Buchdaten und simulierte Ausführung getrennt ausweisen. |
| [11–35](../m1480/audit.md) | Die [Dreifachwarnung](../m1420/README.md) sperrte 49 von 99 großen Verlusten und 180 Gewinner. Beim [Konfliktfilter](../m1435/README.md) umfasste der Bereich der gepaarten Ergebnisdifferenzen null. | Je Sperre vermiedene Verluste, ausgelassene Gewinne und tatsächlich nachrückende Trades betrachten. |
| [36–60](../m1440/README.md) | Derselbe ursprüngliche Korb mit Veto erzielte 2022–24 rund −1.901 und 2025 bis November 2026 rund +1.523. Die Konten starteten je Abschnitt neu. [Längere Haltedauern](../m1455/README.md) verdrängten weitere Einstiege. | Zeitabschnitte separat zeigen. Ein veränderter Ausstieg beeinflusst die spätere Auswahl. |
| [61–80](../m1480/README.md) | Die [relative Stärke](../m1465/README.md) entfernte 109 von 220 großen Gewinnern. Bei 7 Basispunkten je Seite waren 25 von 28 Konten positiv. Ohne die zwei besten Coins und die fünf besten Wochen blieb keines positiv. | Die OI-Sperre im ersten Korb liefert keine belastbare allgemeine Regel. Die Konten teilen viele Trades. |
| [81–85](../m1485/README.md) | 3.657 von 3.829 Terminen waren vollständig. Momentum summierte ab Tag 30 bei 100 Nominal je Einstieg +1.444, ohne 2025 rund −200. Alle vier 99-%-Intervalle der Unterschiede beim Gewinnanteil der besten fünf Wochen enthielten null. | Die Daten erlauben weder einen Gleichwertigkeitsnachweis noch eine Aussage zur Profitabilität allein aus dem Gewinnanteil. |
| [86–90](../m1490/README.md) | Mit Platz- und Kapitalgrenzen sowie Stopps fiel Momentum bis 2024 unter die Mindestgröße für weitere Einstiege. Bei [880 identischen Short-Einstiegen](../m1490/matched.csv) verbesserte der Preisstopp das Netto um 7.258. Im frei nachbelegten Stoppkonto betrug der maximale Rückgang 40,25 %. | Die Wirkung des Stopps ist im Paarvergleich sichtbar. Der Beitrag der Platzvergabe muss separat bewertet werden. |
| [91–95](../m1495/README.md) | Auf denselben 1.068 Trades erzielten feste 250 mit Nettostopp +2.197 bei 17,21 % Rückgang. Die variable Größe erreichte +1.328 bei 19,94 %. Keine der acht Regeln bestand beide kombinierten Belastungstests. | Eine feste Größe ist die passende Kontrolle für Tag 30. Das Ergebnis über drei Altersgruppen entscheidet den Einzelvergleich nicht. |

## Wo die Aussagekraft endet

- **Stichprobe.** Der erste archivierte Handelstag nähert den Start des Kontrakts an. Die [172 fehlenden Ereignisse](../m1485/coverage.csv) können das Bild insbesondere dann verzerren, wenn der Handel vor dem geplanten Ausstieg endete. Auch eine Beschränkung auf gemeinsame Symbole bevorzugt durchgehend beobachtbare Kontrakte.
- **Verlustbudget.** Bei 1.000 Nominal überschritt im Basismodell mit Nettostopp kein Trade 100 Verlust. Bei doppelten Kosten und 50 Basispunkten schlechterer Stoppfüllung [überschritten 494 von 1.070 Trades die Grenze](../m1495/results.csv). Stundenkerzen lassen die Reihenfolge innerhalb der Stunde, reale Warteschlangen und Liquidationen offen.
- **Konzentration.** Das variable [Tag-30-Konto](../m1495/summary.csv) erzielte +1.353 bei 10,78 % Rückgang. Ohne Einstiege 2025, mit doppelten Kosten und schlechterer Stoppfüllung blieben +330. Der nachträgliche Abzug der fünf besten verbleibenden Wochen ergab −463. Dieser Abzug belegt die Abhängigkeit von einzelnen Wochen. Er modelliert keine Neubelegung und liefert keine Verlustwahrscheinlichkeit.

Die [Einzelprüfung der ersten 15 Blöcke](../m1480/audit.md) dokumentiert die verworfenen Varianten. Das Urteil zu M14.96–100 folgt im [Abschlussbericht](README.md).
