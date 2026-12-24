# M13.26–30 · Morgenbericht und Portfolioprüfung

[Vorabregeln #2359](https://github.com/Achi1984/meridian/issues/2359) · [Datenbasis #2357](../neighbors/README.md) · [Referenz #2360](https://github.com/Achi1984/meridian/issues/2360) · [Ergebnisse](results.csv)

**Entscheidung am 24.12.2026 · Keine Freigabe.** Alle sechs historischen Kontoläufe stimmen mit #2357 überein. Das Portfolio bleibt von wenigen starken Einstiegswochen abhängig. Der Paper-Abgleich ist offen. Der lesende M13-Bericht läuft von 25. bis 31. Dezember gegen 08 Uhr Wiener Zeit. Alle bisherigen Konten, Zeitpläne und Bots bleiben unverändert. 2027 bleibt gesperrt.

## M13.26 · Gemeinsames Konto

1.000 USDT Startkapital pro Lauf. Einstiege ab Dezember 2021 bis November 2026. Netto nach Funding und 10 bzw. 20 Basispunkten Ausführungskosten je Seite. Stress entfernt die fünf besten positiven Einstiegswochen des teureren Laufs ohne Neuverteilung. Drawdown aus minütlicher Bewertung des ursprünglichen Kontos.

| Unabhängiger Start | Trades | Netto | Max. Rückgang | Doppelte Kosten | Stress |
|---|---:|---:|---:|---:|---:|
| Gesamt | 257 | +92,63 | 6,98 % | +66,59 | −48,03 |
| Bis Ende 2023 | 51 | +45,79 | 4,78 % | +40,08 | −45,03 |
| Ab 2024 | 205 | +50,96 | 6,82 % | +32,89 | −51,27 |

Eine Position mit Haltedauer über den Jahreswechsel zählt nur im Gesamtlauf. Jeder Teilblock startet neu, die Summen sind daher nicht additiv. Die früheren Datenlücken und die rückblickende Auswahl aus #2357 bleiben bestehen. Die 257 Positionen betreffen 229 Symbole. Das 95-%-Intervall für die Netto-Summe bei einfachen Kosten reicht von −79,87 bis +284,98 USDT. Zirkuläre Vierwochenblöcke, 10.000 Ziehungen mit Seed 1326, 262 Wochen ab Montag 29.11.2021 inklusive Nullwochen. Identische Ziehungen für die vollständigen Reihen. Dabei wird der Kontopfad nach dem Umsortieren der Wochen nicht neu simuliert.

## M13.27 · Woher der Gewinn kommt

| Montag der Einstiegswoche | Seite | Trades | Netto USDT |
|---|---|---:|---:|
| 06.11.2023 | Long | 3 | +38,08 |
| 02.05.2022 | Short | 1 | +22,34 |
| 08.12.2025 | Short | 4 | +21,54 |
| 10.11.2025 | Short | 5 | +18,78 |
| 05.05.2025 | Long | 2 | +18,47 |

Die fünf Wochen lieferten zusammen 119,21 USDT, rund 30,00 % aller positiven Wochenergebnisse. Die übrigen Wochen ergaben −26,58 USDT. Zuordnung des ganzen Trades zur Einstiegswoche, keine kalenderwöchentliche Marktbewertung.

Die Diagnose begrenzt das geplante Risiko bei jedem bereits ausgewählten Einstieg auf 2,50 USDT. Bei normalen Kosten werden 248 Positionen proportional verkleinert. Keine neuen Plätze oder Wiederanlage. Die ursprüngliche Kontogröße bestimmt weiterhin den Ausgangstrade. Das ist eine statische Zerlegung ohne neuen Kontopfad. Die Risikonormierung multipliziert danach alle Beiträge eines Laufs mit dem Verhältnis der ursprünglichen zur gekappten Summe geplanter Risiken. Sie dient ausschließlich dem Vergleich.

| Gesamt | Anteil Top 5 an positiven Wochen | Netto | Ohne Top 5 | Stress |
|---|---:|---:|---:|---:|
| Original | 30,00 % | +92,63 | −26,58 | −48,03 |
| Gekappt | 28,03 % | +48,12 | −9,81 | −19,14 |
| Gekappt und risikonormiert | 28,03 % | +90,46 | −18,44 | −35,26 |

Risikobereinigt beträgt der Stress bis 2023 −44,15 und ab 2024 −40,80 USDT. Das vorab geforderte positive Ergebnis in beiden Blöcken wird verfehlt.

## M13.28 · Unabhängige Kontrolle

Die einfachen Wochen-t-Werte aus [#2358](https://github.com/Achi1984/meridian/issues/2358) lassen sich reproduzieren. Basis 0,26, Marktphase 0,55, Marktphase mit Teilgewinn 0,88 und gemeinsames Portfolio 1,07. Diese deskriptiven Werte berücksichtigen weder Abhängigkeiten noch frühere Strategieauswahl. Der Schwellenwert aus dem Vorschlag wurde nicht als neue Handelsregel eingeführt.

Die Referenz aus Claude-Lauf 51535742129 prüft die Wochensummen mit exakten Brüchen, die Konzentration und den einfachen t-Wert. Die Kontosimulation verwendet den bestehenden Code. Damit ist die unabhängige Prüfung auf die Wochenrechnung begrenzt. Die Archivprüfung stoppt unter anderem bei fehlender Übereinstimmung der Vergleichswerte, doppelten Einstiegen und ungültigen Daten. Ein erfolgreicher Programmlauf ist keine Handelsfreigabe.

## M13.29 und M13.30 · Abgleich am 24.12.2026

Geprüft wurden die GitHub-Zweige v12-young-fixed und v12-young-adaptive mit Stand 07:15 UTC, v12-phase-switch und v12-phase-bull mit Stand 00:00 UTC sowie paper-dashboard-data/meridian-forward-listing.json mit Stand 03:46 UTC. Alle fünf Quellen meldeten null geschlossene Positionen. Die Strategien haben andere Versionen und das historische Fenster endet vor Beginn dieser Beobachtungen. Null vergleichbare Abschlüsse erlauben keine Aussage über Ausführungsabweichungen. Der historische M13-Kandidat ist nicht im Paperbetrieb.

paper.py erwartet zwei vorab vereinheitlichte CSV-Dateien mit genau einer Zeile pro abgeschlossener Ausführung nach Zusammenführung von Teilfüllungen. Gemeinsamer Schlüssel aus venue, version, symbol, side (long oder short), signal_id, signal_time und window_end. Weitere Felder sind entry_time, entry, amount (USDT nominal), fees, funding (vorzeichenbehaftet aus Kontosicht) und net. Uhrzeiten mit Zeitzone. Positive adverse_bp zeigen ungünstigere Paper-Einstiege an. Differenzen in USDT sind absolute Werte und können von abweichenden Größen beeinflusst sein. Fehlende Paare bleiben offen, Dubletten stoppen den Vergleich. Die Morgenprüfung liest Quellen und meldet Lücken. Sie sendet keine Orders, optimiert keine Regeln und verändert keine Daten.

## Reproduktion

Im Verzeichnis validation mit Python 3.12 und NumPy 2.3.5. Die Eingangsdaten für die vollständige Rechnung entsprechen #2357, die Rohartefakte sind zeitlich begrenzt verfügbar.

- python replay.py DATEN schreibt die sechs historischen Journale in dieses Verzeichnis und vergleicht sie mit dem Vorgänger.
- python skeptic.py prüft die archivierten Journale nur lesend.
- python report.py independent vergleicht die Wochenrechnung und erzeugt results.csv.
- python -m unittest und python -m unittest discover -s independent prüfen die Grenzen und Referenzfälle.
- python paper.py MODELL.csv PAPER.csv führt den Abgleich auf vorbereiteten Dateien aus.
