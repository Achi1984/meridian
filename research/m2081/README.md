# M20.81–100 · Wann trägt die Rotation zum Ergebnis bei?

**Entscheidung** Keine Aktivierung. Der einzige vorab festgelegte Filter hält den maximalen Rückgang des kombinierten Kontos in allen vier Szenarien unter 15 %. Im frühen Fenster scheitert die Rechnung ohne die fünf besten Verkaufswochen. Im späten Fenster sinkt der Nettoertrag gegenüber der Referenz. Die isolierte Rotation verliert im frühen Kostenstress trotz Filter.

[Vorabplan #2940](https://github.com/Achi1984/meridian/issues/2940) auf [#2939](https://github.com/Achi1984/meridian/pull/2939). Zwei Entwicklungsfenster vom 29.01.2022 bis 31.12.2023 und vom 29.01.2024 bis 30.11.2026 UTC. 2027 bleibt gesperrt. Keine Parametersuche, keine Änderungen an laufenden Konten.

## 81–85 · Gewinn- und Verlusttrades

[Ausgangskonto](overview.csv) ist ausschließlich das 500-USDT-Teilportfolio 183_half. Die Positionen umfassen ALGO und die übrigen Longs in ADA, DOGE, ETH, SOL und XRP. Jeder Einstieg zählt einmal, auch bei Teilverkäufen. Jede Buchung wird mit den historischen Kursen und Funding aus M20.51 gegengeprüft. Nettowerte enthalten die modellierten Kosten beider Seiten. Jahreszeilen folgen dem Einstiegsjahr. Die beiden Gebührenstufen werden getrennt ausgewertet.

| Einstieg bei 14 bp je Seite | Anzahl | Gewinntrades | Ø Gewinn | Ø Verlust | Netto USDT |
|---|---:|---:|---:|---:|---:|
| 2022 ab 29.01. | 85 | 36 | 9,89 | −8,75 | −72,57 |
| 2023 | 96 | 42 | 6,84 | −7,46 | −61,49 |
| 2024 ab 29.01. | 114 | 66 | 12,88 | −8,99 | +418,69 |
| 2025 | 74 | 43 | 9,15 | −7,02 | +175,64 |
| 2026 bis 30.11. | 61 | 33 | 4,62 | −4,47 | +27,26 |

Rund 67 % des späten Nettos stammen aus 2024. Die Zeitfenster unterscheiden sich in Länge, Signalen und Kapitalbindung. Jahresbeträge sind keine annualisierten Renditen.

## 86–90 · Was den Unterschied ausmacht

- [Zerlegung und Wochenvergleich](bridge.md). Von 755,65 USDT Differenz entfallen rechnerisch 495,56 auf die höhere Trefferquote. Bei den übrigen Longs steigt diese von 41,50 auf 58,86 %, im ALGO-Anteil von 50 auf 52,70 %. Auf einheitliches Nominal von 100 USDT gerechnet steigt der mittlere Nettoertrag von −0,244 auf +1,002 USDT je Einstieg. Der mittlere Gewinn je Gewinner sinkt dabei von 4,09 auf 3,94 USDT.
- [Handelsplatzkontrolle](venue.md). Bei gleicher Börse für die fünf alternativen Longs verbleiben 751,58 USDT Differenz. Der Wechsel erklärt den Befund in dieser Simulation kaum. Eine Ursache für die höhere Trefferquote ist damit nicht bewiesen.

## 91–95 · Was vor dem Einstieg bekannt war

[Marktmerkmale](conditions.csv). Am Einstiegstag D werden die Schlusskurse von D−1 und D−8 verglichen. Marktbreite ist die Anzahl der fünf alternativen Coins mit positiver einfacher Rendite. Relative Stärke ist die Differenz zur BTC-Rendite. Das Basisvolumen des Vortags wird ins Verhältnis zum Median der 20 davor liegenden Tage gesetzt. Volumentage benötigen 96 vollständige Viertelstunden. Bei fehlenden Werten erfolgt kein Ersatz. Für die Schlusskurse genügt die letzte abgeschlossene Kerze mit positivem Volumen. Einheitliche Binance-Spotdaten auch für OKX als externer Indikator. Es wird angenommen, dass der letzte Tagesschluss zum Einstieg bekannt war. Historische Empfangszeiten sind nicht belegt.

Bei 14 bp hatten Gewinner und Verlierer der übrigen Longs in beiden Zeiträumen jeweils im Median nur einen positiven Vergleichscoin. Der Median der relativen Stärke lag bei Gewinnern wie Verlierern unter null. Das Volumenverhältnis der Gewinner war früh niedriger und spät höher als bei den Verlierern. [Funding, Open Interest und Nasdaq](context94.md) wurden ausschließlich zur Beschreibung verwendet. Insbesondere fehlen OI-Daten für 314 der 322 übrigen Longs.

## 96–100 · Vorab festgelegte Handelsfreigabe

Nur die fünf übrigen Longs werden geprüft. Mindestens drei von fünf müssen über sieben Tage zugelegt haben und der gewählte Coin muss BTC übertreffen. Bei Ablehnung bleibt das Kapital unverzinst frei. Es rückt kein Signal nach. ALGO-Signale bleiben unverändert. Die Simulation berechnet Positionsgrößen und Teilverkäufe mit dem jeweils verfügbaren Kapital neu.

[Alle 32 Vergleiche](gates.csv). rotation bezeichnet das isolierte Teilkonto mit 500 USDT. pair enthält zusätzlich das unveränderte eigenständige ALGO-Konto mit 500 USDT. fixed ist die Ausgangsvariante, gate der Filter, algo_only lässt innerhalb der Rotation nur ALGO zu, cash setzt die gesamte Rotation aus. Bei pair bleiben auch in der Cash-Kontrolle die eigenständigen ALGO-Trades bestehen. Die bereits bekannte Überlappung bleibt in der Referenz und der Filtervariante bestehen.

| Konto mit 1.000 USDT | Früh netto | Früh DD | Früh ohne Top 5 | Spät netto | Spät DD | Spät ohne Top 5 |
|---|---:|---:|---:|---:|---:|---:|
| Referenz 7 bp | −8,25 | 19,80 % | −282,50 | +1.115,72 | 9,80 % | +490,36 |
| Filter 7 bp | +89,20 | 12,46 % | −232,38 | +1.025,18 | 8,76 % | +402,47 |
| Referenz 14 bp | −84,04 | 22,40 % | −336,47 | +975,10 | 11,11 % | +369,41 |
| Filter 14 bp | +33,47 | 14,65 % | −269,68 | +924,55 | 9,71 % | +321,15 |

Netto in USDT nach modellierten Kosten und Funding. DD enthält offene Positionen auf dem 15-Minuten-Raster. Ein fehlender früher Bewertungszeitpunkt je Fall mit ALGO. Extremwerte zwischen Beobachtungen können fehlen. Top 5 sind die fünf besten positiven ISO-Verkaufswochen je Variante ohne Neusimulation. Für die Freigabe müssen je Fall Netto und Netto ohne Top 5 positiv sein, DD unter 15 % liegen und das Netto die Referenz übertreffen. Kein Modell erfüllt dies durchgängig.

[Abgelehnte Einstiege](shadow.csv) mit ursprünglichem Nominal bei 14 bp. Früh wurden 99 von 147 Longs ausgelassen, darunter 41 Gewinner. Ihr gemeinsames Ergebnis betrug −113,08 USDT. Spät waren es 114 von 175, darunter 65 Gewinner mit insgesamt +50,52 USDT über alle 114. Diese Beträge unterscheiden sich wegen der veränderten Positionsgrößen vom neu berechneten Kontounterschied.

## Reproduktion

Python 3.11 mit PyArrow. Die Ausgangsdaten bleiben in den bestehenden Archiven. OLD ist der M19-Modulordner, DATA der historische Cache mit controls205.json, FIXED die fixed.csv aus #2939, INPUT die Eingaben aus #2934, PRICES der lokale RE134-Stand prices.parquet. Alle fünf Umgebungsvariablen als absolute Pfade exportieren. Im Modulordner ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #2941](https://github.com/Achi1984/meridian/actions/runs/52090015037) liefert die Kontrollrechnung für 46 Gruppen. [Copilot #2943](https://github.com/Achi1984/meridian/pull/2943) prüft 322 verschiedene Long-Entscheidungen. Beide Funktionen liegen als separate Referenzen vor. Keine unabhängige Verifizierung der Rohpreise oder realen Ausführungen.
