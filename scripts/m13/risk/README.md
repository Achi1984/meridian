# Meridian 13 · Gemeinsame Kontosimulation M13.06 bis M13.10

[Vorabregeln #2346](https://github.com/Achi1984/meridian/issues/2346) · [Eingangsstudie #2339](https://github.com/Achi1984/meridian/pull/2339) · [Gegenprüfung #2347](https://github.com/Achi1984/meridian/issues/2347)

**Keine Variante besteht die Freigabekriterien.** Forschung auf bekannten historischen Daten, 2027 bleibt reserviert. Keine Änderung an der Ausführung der Paperbots. Dieses Modul hat keinen Netzwerkzugriff und keine Orderfunktion.

## Ergebnisse auf je einem Konto mit 1.000 USDT

Je Variante teilen alle gleichzeitig offenen Shorts dasselbe Kapital. Netto nach Funding, Gebühren und modellierter Slippage in USDT. Stress entfernt die fünf besten Einstiegswochen aus dem jeweiligen Lauf mit verdoppelten Kosten. Kapital und Slots werden dabei nicht neu verteilt.

| Ausstieg | Tiefengewichtung | Trades | Netto | Max. Rückgang | Doppelte Kosten | Stress |
|---|---|---:|---:|---:|---:|---:|
| 10 % | nein | 400 | −15,03 | 10,57 % | −29,23 | −137,42 |
| 10 % | ja | 376 | −25,79 | 9,32 % | −28,83 | −89,94 |
| Volatilität | nein | 384 | +22,92 | 9,30 % | +5,85 | −97,95 |
| Volatilität | ja | 360 | −14,75 | 8,92 % | −21,52 | −75,98 |

Volatilitätsstopp ohne Tiefengewichtung bei neuem Start bis Ende 2023 +45,42 und ab 2024 −26,64. Zwei Signale mit Haltedauer über den Jahreswechsel zählen nur im Gesamtlauf. Keine historische Zwangsliquidation und keine Tages- oder Dauersperre. Das ist bei höchstens 101,70 USDT gleichzeitiger Modellmargin kein Belastungsnachweis für höhere Hebel.

Ergebniszerlegung nach dem Test, keine weitere Handelsregel. Beim Volatilitätsstopp sind 107 Signale durch volle Plätze und 58 durch Korrelation ausgeschlossen. Die alte Einzelrechnung für alle 549 Einstiege ergab +237,02 USDT bei je 100 USDT. Die tatsächlich ausgewählten 384 Einstiege zu ebenfalls je 100 USDT ergeben +67,62. Erst mit den tatsächlich zulässigen Größen verbleiben +22,92. Die 100-USDT-Gegenrechnungen sind keine freigegebenen Kontoverläufe. 53 Verluste überschritten den geplanten Betrag einschließlich modellierter Ausführungskosten. Schlechtester Trade BLURUSDT am 27.06.2023 mit −8,32 bei geplant 5,45. Funding und Kurssprünge sind durch das Einstiegsbudget nicht gedeckelt.

### Verlustüberschreitungen und Gewinnwochen

Nachträgliche Diagnose mit `python attribution.py` aus den archivierten Zeilen für den Volatilitätsstopp ohne Tiefengewichtung bei 10 Basispunkten je Seite. Die 53 Überschreitungen summieren sich auf 13,32 USDT über dem jeweiligen Plan. Bei 43 wäre das Budget auch ohne Funding überschritten worden. Bei BLUR fiel kein Funding an. Die fünf besten Einstiegswochen trugen zusammen 120,38 USDT bei. Ohne sie verbleiben −97,45 USDT bereits bei einfachen Kosten. Das belegt eine hohe Konzentration in dieser Stichprobe. Eine Aussage zur statistischen Signifikanz gegenüber anderen Trendfolgern erfordert einen separaten Vergleich auf identischen Daten.

## Modell und Grenzen

- M13.06 und 07. 549 vollständig belegte Tag-60-Einstiege aus #2339, 120 Stunden ab 00 UTC. Gleichzeitige Einstiege alphabetisch. Vor neuen Positionen werden fällige Ausstiege abgerechnet. Minütliche Bewertung einschließlich Ausstiegsreserve. Tageswechsel nach Abrechnung des Mitternachtskurses. Ab 3 % Tagesverlust wird bis zum nächsten UTC-Tag gesperrt. Ab 5 bzw. 10 % Rückgang vom Höchststand sinkt das Einzelrisiko auf die Hälfte bzw. ein Viertel. Ab 15 % Glattstellung und dauerhafter Stopp.
- 0,5 % Stopprisiko pro Einstieg, 1,5 % Summe der anfänglichen Risikobeträge bei Aufnahme, maximal 100 USDT Nominal je Signal. Bei Kosten f je Seite und Abstand d beträgt der geplante Verlust je USDT d + f × (2 + d). f ist 0,001 bzw. 0,002. Optional Multiplikation der zulässigen Größe mit min(1, kleinere Vortagstiefe bei ±1 % / 100.000). Fehlende Tiefe sperrt dann den Einstieg. 28 solcher Fälle. Abweichend vom früheren Test ohne Einzelstopp haben alle Varianten hier einen Stopp.
- M13.08. Linearer Short, Modellhebel 2, Cross-Margin. Initial 50 % des Nominals, laufende Margin auf aktuellem Wert. Bei Equity bis 5 % des laufenden Nominals sofortige Modellliquidation mit 0,5 % Zusatzabzug. Synthetische Grenzen, keine Nachbildung einer bestimmten Börse. Minuten-Open als Mark-Ersatz, keine Intraminuten-Marginprüfung. Markkurse für Funding nach Einstieg bis einschließlich Ausstieg. Stopp zum Maximum aus Schwelle, Open der Triggerminute und Folge-Open. Volatilität wie #2339. Risikogrenzen werden zum beobachteten Preis ausgeführt. Tatsächliche Gaps können größer sein.
- M13.09. Höchstens drei gleichzeitige Positionen. Keine zweite bei absoluter Pearson-Korrelation ab 0,70 zu einer offenen Position. 30 gemeinsame tägliche Open-Renditen bis D−1, unvollständige oder konstante Historie sperrt zusätzliches Risiko. Es gibt keine automatische Rotation.
- M13.10. Sieben synthetische Fehlerfälle plus Grenztests. Flash Crash und adverse Gegenbewegung, alter Feed, doppelte Order nach Serialisierung, fehlende Stopdeckung, Timeout, Zeitzone, Teilfüllungen. Bei unbekannter Order oder fehlendem Schutz blockiert das Modell neue Risiken bis zur Klärung. Kein echter Neustart eines Börsendienstes, keine Garantie über das Verhalten einer Börse. Im historischen Lauf werden synchrone Daten und vollständige Ausführung angenommen.
- Die Ergebnisprüfung erfordert mindestens 50 Trades, positives Netto und positiven kombinierten Stress in beiden Blöcken, keine Zwangsliquidation und keine Dauersperre. Das Gesamtergebnis ist ebenfalls ausgewiesen. Keine Nachoptimierung oder unabhängige Bestätigung.

## Reproduktion

Python 3.12 und numpy 2.3.5. Im Ordner python -m unittest -v für Störfälle und python check.py für Gebühren, Funding, Platzbelegung und Wochenaggregation der 3.040 archivierten Tradezeilen. Die acht Gesamtläufe überlappen sich und enthalten dieselben historischen Signale. results.csv enthält zusätzlich 16 Läufe für die zwei Teilperioden.

Vollständiger Lauf mit python run.py PFAD. Der Eingabeordner enthält days0.csv bis days7.csv aus GitHub Actions 51344183535, extra0.jsonl bis extra7.jsonl aus 51430150730, stop/cases0.csv und stop/cases1.csv aus #2335 sowie dyn/raw0.gz bis dyn/raw7.gz aus 51432768171 und dyn/ledger.csv aus den sieben ledger.part-Dateien von #2339. files.sha256 fixiert die Eingaben. Rohartefakte sind zeitlich begrenzt verfügbar. Die Prüfung der archivierten Ergebnisse benötigt keinen Download dieser Rohdaten.
