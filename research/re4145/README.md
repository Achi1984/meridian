# RE41–45 · Was die Reihenfolge der Kurse beiträgt

**Keine Freigabe.** Die Reihenfolge Tief vor Hoch begrenzt den Verlust im frühen Fenster gegenüber der reinen Spanne. Im späteren Fenster verschlechtert sie das Ergebnis. Die 24 ALGO-Bücher erlauben eine Mengenprüfung, keine Schätzung des Maker-Ertrags. [Vorabplan](PLAN.md) zu #2791 vor Auswertung im Commit e99e8a9. Isoliert auf #2790.

## RE41–43 · Sechs Spotmärkte

[Binance Volatility Bot](https://github.com/CyberPunkMetalHead/Binance-volatility-trading-bot/blob/c91fcdb016987676fd803041627d966385f23249/Binance%20Detect%20Moonings.py) versieht die Spanne mit einem Vorzeichen anhand der Extremzeitpunkte. Hier wird nur die Signalidee adaptiert. Fünf aufeinanderfolgende Viertelstundenschlüsse, erster Zeitpunkt bei Gleichstand, strenge 3-Prozent-Grenze. Eine Stunde Haltedauer, während Wartezeit und Position kein weiteres Signal desselben Coins. Wiedereinstieg frühestens auf Signal beim Verkauf. Kein Original-Stop oder Take-Profit. BTC, ETH, ADA, DOGE, SOL und XRP haben je ein Sechstel des Kontos mit Wiederanlage. Ausführung am verzögerten Open, Kosten pauschal je Seite. Keine historische Prüfung von Mindestorder, Tickgröße, Spread oder Markteinfluss.

Netto in USDT je 1.000 Startkapital. Früh 29.01.2022 bis 31.12.2023, spät 29.01.2024 bis 30.11.2026 UTC. Standardverzögerung 15 Minuten.

| Regel | Früh 7 bp | Spät 7 bp | Früh 14 bp | Spät 14 bp |
|---|---:|---:|---:|---:|
| Tief vor Hoch | −203,46 | −253,20 | −405,28 | −461,27 |
| Spanne ohne Reihenfolge | −393,91 | +207,48 | −632,27 | −413,87 |
| Anstieg vom ersten zum letzten Schluss | −246,64 | −169,68 | −407,79 | −387,47 |

Die gefilterte Strategie verbuchte 1.393 und 1.742 Verkäufe bei 15 Minuten Wartezeit. Maximaler Rückgang bei 7 bp 28,19 % bzw. 28,28 %. Im späteren Fenster bleiben für BTC und ETH einzeln +4,39 und +19,68 USDT aus rund 166,67 Startkapital, ohne die fünf besten Trades −16,88 und −18,37. Keine nachträgliche Coin-Auswahl. Der einzige positive Korblauf verliert ohne die fünf stärksten Verkaufswochen 261,63 USDT. Das Entfernen positiver Beiträge erfolgt bei festen Beträgen. Unterschiedliche Sperrzeiten nach verschiedenen Einstiegen machen den Vergleich zu einem Vergleich ganzer Regeln, nicht zu einem kausalen Effekt einzelner Signale.

[126 Auswertungen](scores.csv) enthalten 18 Körbe mit jeweils sechs Teilkonten. n zählt Abschlüsse, net das Nettoergebnis, dd_pct den maximalen Rückgang aus Schlussbewertungen und Verkaufserlösen. no5 und no5weeks ziehen die fünf größten positiven Abschlüsse bzw. positiven ISO-Wochensummen ab. missed erfasst unvollständige Ausführungsfenster inklusive Periodenende. Je Markt fehlen fünf Slots vom 24.03.2023 12:45 bis 13:45 UTC. Keine Interpolation. Aus dem Raster ausgeschlossene Signale sind keine beobachteten Orderablehnungen. Die beiden historischen Fenster sind bereits für andere Meridian-Tests genutzt.

## RE44–45 · Bestandsabhängige Mengen

[Hummingbot](https://github.com/hummingbot/hummingbot/blob/3351adad0a09f6a57a202219d3e52fe794672421/hummingbot/strategy/pure_market_making/inventory_skew_calculator.pyx) passt die Mengen an den Abstand zum Zielbestand an. Hier wird die Logik auf hypothetische USDT-Nominale übertragen. [Messwerte](quotes.csv) auf den [24 OKX-ALGO-Swap-Büchern](books230.csv) aus #2783 vom 26.12.2026, rund 4 Minuten. Keine reale Spotbestandsserie.

| Hypothetischer Anteil | Kauf / Verkauf USDT | Aktive Seiten über sichtbarem Volumen am eigenen Bestpreis |
|---|---:|---:|
| Statisch oder 50 % | 100 / 100 | 35 von 48 |
| 30 % | 200 / 0 | 21 von 24 |
| 70 % | 0 / 200 | 20 von 24 |

Die Anpassung lenkt die Menge zum Zielbestand. An den Rändern fällt eine Seite vollständig weg. Die jeweils andere Seite verdoppelt sich. Eine größere eigene Quote als der sichtbare Bestand am selben Preis zeigt die Größenordnung, keine Füllwahrscheinlichkeit. Für eine belastbare Bewertung fehlen fortlaufende Buchänderungen, aggressive Trades, Warteschlange und eigene Orderereignisse.

## Reproduktion

Python 3.11+, pandas 2.2, NumPy. Im Verzeichnis research/re4145 zuerst python study.py --download oder python study.py mit dem vorhandenen M19-Cache. Dann python -m unittest -q und python audit.py. Die [354 Monatsarchive](manifest.csv) sind gegen Begleitprüfsummen geprüft. Das Journal entsteht lokal als journal.csv mit SHA-256 bc96d2db8a8ad1478da26d65356eddff39e20b6b7deb804f237b3e0b3be9122b. Keine Daten nach November 2026 für die Spotrechnung. Die Buchstichprobe ist separat.

[Claude #2792](https://github.com/Achi1984/meridian/issues/2792), [Workflow](https://github.com/Achi1984/meridian/actions/runs/52067790551), Artefakt 17959407040 liefert signals.py und test_signals.py. Die Referenz rechnet auf ganzzahligen Preiseinheiten mit Brüchen. Copilot-Zuweisung #2793 durch GitHub mit 403 abgelehnt. Lokale Mengentests prüfen 101 Bestandswerte auf Symmetrie, Richtung, Nichtnegativität und konstante Summe.

18 Tests bestanden. Alle drei Signale stimmen für 1.001.562 vollständige Fenster überein. 34.461 Abschlüsse über alle Varianten inklusive Kostenwiederholungen mit separater Produktrechnung kontrolliert.
