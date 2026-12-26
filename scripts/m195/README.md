# M19.39–48 · Wann lohnt sich der Einstieg bei ALGO?

**Den Soforteinstieg und fünf Minuten Wartezeit mit gemeinsamem Ausstieg als Vergleich behalten. Keine neue Handelsregel aktivieren.** Das Warten hat historisch den Rückgang verringert und den Gewinn erhöht. Der mögliche Vorteil je Signal ist klein im Verhältnis zur Streuung. Eine zusätzliche Kaufbedingung nach fünf Minuten würde viele der großen Gewinne ausschließen.

[Vorabplan #2625](https://github.com/Achi1984/meridian/issues/2625) · [Vorgänger](../m194/README.md) · [123 Einzelpfade mit den fünf Schlusskursänderungen](signals.csv) · [54 Konten](accounts.csv) · [Jahresbeiträge nach Konto-ID](annual.csv)

## M19.39–40 · Die ersten fünf Minuten

Von 26.02.2022 bis einschließlich 20.12.2026 UTC gab es 123 ALGO-Long-Signale nach dem Kaufdruckfilter aus M19.29. Auf OKX folgten sie auf einen Rücksetzer mit hohem Volumen. Bei Binance lag der aggressive Kaufanteil im Perpetual über 50 % und am Spotmarkt höchstens bei 50 %. Achtmal war der einzige Platz bereits belegt. Die lückenlose Fundinghistorie begrenzt den Rückblick. [Datenprüfung und Bezug](paths/README.md) für 123 × 721 Minuten. Alle ersten 615 Minuten hatten Umsatz.

Median der Änderung seit dem ersten möglichen Einstieg bis zum jeweiligen Minutenschluss in Prozent. Die [späteren Ergebnisse](groups.csv) sind ausschließlich rückblickende Gruppen. Ein großer Gewinn erreicht mindestens 2 % des eingesetzten Nominals netto beim Soforteinstieg. [Alle Minutenwerte](profile.csv).

| Gruppe | n | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| Alle | 123 | 0,000 | −0,037 | −0,069 | −0,064 | −0,069 |
| Große Gewinne | 23 | +0,058 | −0,026 | 0,000 | 0,000 | +0,166 |
| Kleine Gewinne | 44 | −0,052 | −0,019 | −0,059 | −0,091 | −0,034 |
| Verluste | 48 | −0,054 | −0,106 | −0,099 | −0,185 | −0,182 |

55 Schlüsse positiv, 67 negativ, einer unverändert. Von den 115 belegten Signalen schlossen nach fünf Minuten 12 von 23 großen und 21 von 44 kleinen Gewinnern sowie 17 von 48 Verlierern positiv. Die frühen Rückgänge der großen und kleinen Gewinner waren ähnlich (mediane Tiefs −0,271 % und −0,254 %). Das spätere Hoch der großen Gewinne lag im Median in Minute 210, das der Verlierer in Minute 23,5. Diese Hochpunkte sind im Voraus unbekannt. MFE und MAE messen das höchste Hoch und tiefste Tief bis einschließlich Minute 240 relativ zum Start. Bei Gleichstand zählt das erste Auftreten. In signals.csv sind Preisänderungen Bruchteile, rv_pct ist Prozent, vol1–5 sind Kontrakte, die beiden Limitindizes beginnen bei null.

## M19.41 · Warten und Richtung getrennt prüfen

Ein Platz je Konto, Start 1.000 USDT, Einsatz höchstens 1.000 und höchstens verfügbares Kapital. Modellierte Gebühren samt Slippage von 7 oder 14 Basispunkten je Seite auf den jeweiligen Umsatz, dazu OKX-Funding nach M19.29 (Eintritt ausgenommen, Austritt eingeschlossen). Die folgende Tabelle zeigt Nettogewinne in USDT. Der letzte Stresstest zieht vom 14-bp-Ergebnis die fünf besten positiven ISO-Einstiegswochen in UTC ab. Kein neuer Kapitaleinsatz nach rechnerischer Entfernung. Die Einzelkonten enthalten zusätzlich den Abzug der drei besten Trades. Maximaler Rückgang bei 7 bp an Minuteneröffnungen, inklusive Abschluss und Kosten. Das feinere Raster erfasst stärkere Ausschläge als die Viertelstunden von M19.29, kann intraminütige Verluste aber unterschätzen.

| Einstieg → Ausstieg ab Signal | Trades | 7 bp | Rückgang | 14 bp | 14 bp ohne Top 5 Wochen |
|---|---:|---:|---:|---:|---:|
| Sofort → 240 | 115 | +572,07 | 21,43 % | +406,24 | −149,16 |
| +5 → 240 | 115 | +650,83 | 17,15 % | +484,43 | −49,12 |
| +6 → 240 | 115 | +677,22 | 18,25 % | +510,53 | −47,19 |
| +5 → 245 | 115 | +624,76 | 16,60 % | +457,95 | −69,24 |
| +6 → 246 | 115 | +694,61 | 17,63 % | +527,15 | −24,79 |
| +5 positiv → 245 | 50 | +270,84 | 14,62 % | +199,67 | −180,19 |
| +5 negativ → 245 | 67 | +368,08 | 17,19 % | +269,87 | +10,51 |
| +6 nach negativem Fünfminutenschluss → 246 | 67 | +371,61 | 18,06 % | +274,47 | −1,09 |

Der Schluss von Minute fünf ist erst zum Beginn von Minute sechs bekannt. Ausführung dort ist idealisiert. +6 lässt eine weitere Minute Reaktionszeit. Die Varianten mit festem Endpunkt isolieren den Einstieg. Bei voller Haltedauer verschiebt sich auch der Ausstieg. Jedes Konto entscheidet neu über belegte Plätze. So rücken zuvor blockierte Signale nach. Eine umsatzlose Ausstiegsminute betrifft jeweils einen möglichen Termin bei +245, +246 und +480. Die Spalten next_volume_net und next_volume_no5w wiederholen das Konto mit Ausstieg zur nächsten Minute mit Umsatz. Bei +5 → 245 sinkt das Ergebnis auf +624,21. Umsatz garantiert keine Ausführung.

Bei +5 → 240 brachten 2022 und 2023 zusammen −96,63 USDT, 2024 und 2025 +606,92 und 2026 +140,54. Der negative Fünfminutenschluss übersteht den kombinierten Stresstest bei sofortiger Reaktion nur knapp. Eine Minute später dreht das Vorzeichen. Auch Rückeroberung, Schluss im oberen Viertel der Spanne und hohes Volumen (mehr als ein Drittel des vorherigen Viertelstundenumsatzes) scheitern unter derselben Belastung.

[Ergänzende Unsicherheitsanalyse](contrast.csv) aller 123 Signale, je 1.000 USDT isoliert, gemeinsames Ende +240, 7 bp. Für die Wartezeit wird jedes Signal mit sich selbst verglichen. +5 bringt durchschnittlich +0,45 USDT (95-%-Intervall −0,74 bis +1,62), +6 bringt +0,53 (−0,69 bis +1,74). Bei jeder einzelnen Signalbedingung wird der mittlere Nettoertrag mit dem Rest verglichen. Alle Intervalle enthalten null. 20.000 Bootstrap-Stichproben ganzer 28-Tage-Blöcke ab 01.01.2021, Seed 2625, Perzentile 2,5 und 97,5. Explorativ, keine simultanen Vertrauensgrenzen. Die Daten waren bereits in früheren Auswertungen enthalten. Ein unabhängiger Nachweis steht aus.

## M19.42–43 · Limits und Volatilität

Bei einem Limit 0,5 % unter dem ersten Open ergaben 38 Ausführungen −20,42 USDT. Bei halbem Einsatz dort und einer zweiten Hälfte bei −1 % wurden 26 Aufträge nur zur Hälfte und 12 vollständig ausgeführt. 85 Signale blieben ohne Kauf. Netto +51,00 bzw. +15,47 bei doppelten Kosten, dann ohne fünf beste Wochen −195,13. Gültig für die ersten fünf Minuten, nur bei Unterschreiten mit Umsatz. Keine Gutschrift für bessere Kurse. Bestellung am ersten Open und vollständige Ausführung der berührten und durchhandelten Teilmenge sind Annahmen. Die Warteschlange ist unbekannt.

Die Summe quadrierter logarithmischer Viertelstundenrenditen der letzten 24 Stunden wird mit dem Mittel der sieben vorherigen, getrennten Tagesfenster verglichen. Die Wurzel der Summe ergibt die ausgewiesene Volatilität. Die erhöhte Varianz erfasste 19 von 23 großen Gewinnern, aber auch 37 von 48 Verlusten. Das eigene Konto erzielte +251,59 bei 27,06 % Rückgang. Ohne drei Top-Trades blieben −61,71.

## M19.44–47 · Haltedauer, Marktvergleich und Shorts

- 30, 60, 120, 240, 480 und 720 Minuten ab Signal ergaben −204,05 / −15,35 / +75,03 / +572,07 / +822,54 / +758,17 USDT. Selbst 480 Minuten kippen ohne die fünf besten Wochen auf −62,92. Die Zahl der handelbaren Signale verändert sich durch die Haltedauer.
- [Relative Stärke](relative/README.md) gegenüber BTC, ETH und dem Median von ADA, ATOM, AVAX, DOT und SOL lieferte keinen belastbaren Zusatzfilter. Dort erfolgt die Bewertung auf Viertelstundenbasis.
- [Übertragung](transfer/README.md) der ursprünglichen Kaufdruckregel auf SOL, XRP, ADA und DOGE ab 2024 mit ETH und ENA als Kontrollen. Bei 14 bp je Seite ergaben sich in dieser Reihenfolge +148,64, −213,40, −336,38 und +22,92 USDT. Nach Abzug der fünf besten Wochen verloren alle vier auch bei 7 bp. Separate Konten, keine Addition. Die Minutenanalyse bezieht sich auf ALGO.
- Short nach Schluss unter dem Tief der Signalviertelstunde verlor bei 36 Abschlüssen 243,09 USDT. Die breitere Short-Kontrolle unter dem Einstiegskurs verlor 449,24. Beide bleiben bei zusätzlicher Reaktionsminute negativ.

## M19.48 · Gegenprüfung und Reproduktion

[Claude #2628](https://github.com/Achi1984/meridian/pull/2628) stimmt bei zehn Feldern einschließlich beider Limitzeitpunkte in allen 123 Fenstern überein. Die frühere Referenz aus #2609 bestätigt Brutto, Kosten, Funding und Netto für 3.948 simulierte Abschlüsse über 54 Konten. Damit sind Berechnungen geprüft. Datenquellen, Ausführbarkeit und Strategieauswahl bleiben separate Risiken. Die Copilot-Zuweisung #2627 wurde abgelehnt. Die Tests für gestaffelte Aufträge wurden lokal übernommen.

Mit den [Eingaben des Vorgängers](../m194/README.md) und den [Minutenfenstern](paths/README.md) aus diesem Verzeichnis vor dem Wiener Jahreswechsel ausführen. Für verify.py beide unabhängigen Referenzverzeichnisse unter /tmp/ref/scripts bereitstellen. Das vollständige Journal entsteht lokal. Die beiden Marktstudien enthalten eigene Reproduktionsanleitungen.

```sh
for d in . paths relative transfer; do (cd "$d" && python -B -m unittest -q) || exit 1; done
python -B study.py /tmp/m194 /tmp/m195/paths /tmp/m195out
python -B contrast.py /tmp/m195out
PYTHONPATH=/tmp/ref python -B verify.py /tmp/m194 /tmp/m195/paths /tmp/m195out
for f in accounts groups signals profile contrast annual; do cmp "$f.csv" "/tmp/m195out/$f.csv" || exit 1; done
```

Kein Eingriff in Paperbetrieb oder Konfiguration. 2027 bleibt gesperrt.
