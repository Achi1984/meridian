# M13.86–90 · Binance 2026 und Risiko des Börsenmixes

24.12.2026 · [Vorabplan #2396](https://github.com/Achi1984/meridian/issues/2396) · [Claude #2397](https://github.com/Achi1984/meridian/issues/2397) · [Grundlage](../ok85/README.md)

**Der Mix erhält Forschungspriorität. Keiner der drei Kandidaten wird für einen neuen Vorwärtstest freigegeben.** Unveränderte D7-Shorts vom 01.12.2021 bis 30.11.2026 UTC, mit unterschiedlichen Listingzeiträumen. 2027 ist gesperrt. Keine Konten, Zeitpläne oder laufenden Tests verändert.

## M13.86 · Wo entstehen die Binance-Verluste?

[Zerlegung](loss_groups.csv) für die Einzelmodelle aus M13.85, je 1.000 USDT Startkapital, 10 Basispunkte je Seite. Beträge in USDT. Kosten sind der modellierte Abzug für die Ausführung.

| Markt und Einstieg | Trades | Gewinntrades | Stopps | Kursbeitrag | Kosten | Funding | Netto |
|---|---:|---:|---:|---:|---:|---:|---:|
| Binance vor 2026 | 114 | 57 | 54 | 160,16 | −7,82 | −2,99 | 149,35 |
| Binance 2026 | 15 | 4 | 9 | −1,08 | −1,04 | −3,92 | −6,04 |
| OKX vor 2026 | 34 | 17 | 16 | 102,87 | −2,58 | −2,44 | 97,85 |
| OKX 2026 | 7 | 4 | 3 | 23,29 | −0,58 | −1,08 | 21,63 |

Die neun gestoppten Binance-Trades 2026 verloren 33,94 USDT, sechs Zeitabläufe brachten 27,90 USDT zurück. Auch ohne den größten Verlust ACU blieben −0,11 USDT. Bei negativem BTC-Vorlauf innerhalb des ±5-%-Bandes waren es −3,71 USDT aus vier Trades, sonst −2,33 aus elf. Gebühren und Funding verstärkten einen bereits negativen Kursbeitrag. Sie erklären den Rückgang der Trefferquote nicht.

Der Median des typischen Minutenumsatzes der Vorstunde fiel von 31.150 auf 6.342 USDT. Die jeweils kleinere Buchseite im 1-%-Band am Vortag fiel im Median von 136.968 auf 40.610 USDT (106/114 bzw. 15/15 Beobachtungen). Die mediane Veränderung des Open Interest am Vortag ging von +1,09 % auf +0,07 % zurück (113/114 bzw. 15/15). Für OKX fehlen entsprechende OI- und Tiefenreihen. Bei kleinen, unterschiedlichen Stichproben lässt sich daraus keine Ursache ableiten.

**Positionsgrößen.** [2026 einzeln](loss_2026.csv) und [Gewichtungseffekt](attribution.csv). Bei 50 USDT je Einstieg ergäben sich auf Binance +12,28 USDT. Bei gleichem Gesamtvolumen von 518,11 USDT und gleichmäßiger Verteilung ergäben sich +8,48 statt −6,04. FIGHT erklärt 13,45 der 14,52 USDT Differenz. Ohne FIGHT ergibt die zweite Rechnung −14,24 USDT. Sie verändert die Gewichtung nachträglich unter Beibehaltung der Ausstiegsanteile und kann Mengen- oder Umsatzlimits verletzen. Kein handelbares Gegensignal.

## M13.87 · Reicht das Orderbuch?

[Teilausführungen](liquidity.csv) im Mix, 10 Basispunkte je Seite. Verzögerungszeilen bei OKX separat lesen.

- Alle 158 modellierten Einstiege lagen innerhalb von 1 % des Umsatzes der vorigen Minute. Für den Verkauf beim Short-Einstieg ist die Geldseite entscheidend. Für keinen Einstieg liegt hier ein hinreichendes Gebotsbuch vor. Die [Vortagsdiagnose](prior_band.csv) deckt 111 von 118 Binance-Einstiegen ab.
- Für 47 von 48 OKX-Rückkäufen reichten die 20 Briefstufen bei 0 und 5 Sekunden Verzögerung aus. Ein Datensatz fehlte jeweils. 120 von 129 Binance-Rückkäufen lagen innerhalb der archivierten aggregierten Briefseite bis 1 % Abstand. Neun blieben offen. Das Band liefert keinen genauen Ausführungspreis.
- Neun Schlusskäufe überstiegen 1 % des Vorminutenumsatzes. Acht Binance-Schlusskäufe unterschritten die angenommene 5-USDT-Grenze. Das sind getrennte Prüfungen. Die historische Gültigkeit der Mengenfilter und Ausnahmen bleibt ungeklärt. Preise und Ergebnisse werden wegen dieser Diagnosen nicht umgeschrieben.

## M13.88 · Doppelte Risiken

[21 gemeinsame Symbole](symbols10.csv), davon zwölf mit tatsächlich überlappenden Haltedauern. Enden und neue Einstiege zur selben Minute gelten als getrennt. Fünf der zwölf verloren auf beiden Börsen. Die vollständigen Trades der zwölf Symbole trugen +29,94 USDT bei, davon allein NEIROETH +23,88. [Neun von 29 gemeinsam aktiven Einstiegswochen](common10.csv) waren auf beiden Seiten negativ, zusammen −39,75 USDT. Dies sind nach Einstiegswoche gruppierte Gesamtergebnisse, keine Wertänderungen eines Wochenkontos.

## M13.89 · Minutengenaue Bewertung

[Risikowerte](risk.csv) aus den Minuten-Eröffnungspreisen, offenen Teilmengen, kumuliertem Funding und Kosten beim jeweiligen Kauf und Verkauf. Stopp zum hinterlegten Modellpreis. Alle sechs Endwerte stimmen mit M13.85 überein. Claudes unabhängige Referenz kontrolliert die Berechnung des Rückgangs aus der Kontokurve. Die Bewertung erfasst keine Ausschläge innerhalb einer Minute. Das Bruttonominal ist der Marktwert offener Positionen, keine Marginanforderung.

| Modell | Netto | Max. Rückgang | Max. Bruttonominal | Gleichzeitige Positionen | Rückgang bei 20 bp | Stress netto |
|---|---:|---:|---:|---:|---:|---:|
| Binance | 143,31 | 2,73 % | 97,98 | 3 | 2,71 % | 20,69 |
| OKX | 119,47 | 2,57 % | 96,73 | 2 | 2,59 % | 19,26 |
| Mix 500 + 500 | 129,24 | 2,05 % | 76,56 | 5 | 1,93 % | 37,66 |

Der höchste Rückgang im Mix lag zwischen 30.09.2025 15:32 und 25.10.2025 02:05 UTC. Die 20-bp-Rechnung übernimmt die gesondert berechneten Größen der teureren Simulation. Deshalb kann ihr Rückgang niedriger ausfallen. Stress netto entfernt zusätzlich die fünf besten positiven Einstiegswochen der jeweiligen Variante. Dies ist ein gesonderter Ertragsvergleich.

## M13.90 · Entscheidung

[Auswahl](decision.csv) unter drei bereits untersuchten Modellen. Alle liegen unter 10 % maximalem Rückgang und bleiben im kombinierten Stress positiv. Der Mix hat das höchste Stressergebnis. Der bereits berechnete Holm-Wert von 0,8296 über 129 Versuche liegt über 0,05. Er bezieht sich auf das Gesamtergebnis, nicht auf den Unterschied zwischen Börsen. Auch die Ausführungsbelege reichen nicht aus. Keine neue Strategieoptimierung. Als Nächstes würden am meisten zeitgenaue Gebotsbücher und historische Filter je Ordertyp helfen.

### Reproduktion

Im Ordner ok90 mit den archivierten Eingaben der Vorgänger ausführen. Die Dateien legcheck0 bis legcheck3 dokumentieren die Einzelprüfungen. Der temporäre Zwischenschritt legs.tmp wird lokal erzeugt.

```sh
python loss90.py
python risk90.py
python decision90.py
python -m unittest discover
python -m unittest discover -s independent90
```
