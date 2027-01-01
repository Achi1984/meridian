# BTC71–80 · Holen Altcoins nach einem BTC-Ausbruch auf?

[Vorabregeln #3554](https://github.com/Achi1984/meridian/issues/3554) · [Vorstudie](../btc02-10/README.md) · [Einzelereignisse](events.csv) · [Ergebnisse](results80.csv)

**Entscheidung** · Kein belastbarer Aufholeffekt. Januar bis November 2026 ergaben 18 Long- und 19 Short-Ereignisse mit auswertbaren Kursen. Die Nachzügler lagen beim vorab gewählten Vergleich mit 3× und 11 Basispunkten je Seite im Mittel 2,55 Prozentpunkte je Ereignis auf die eingesetzte Margin hinter den stärkeren Coins. Das gepaarte 95-%-Intervall reicht von −8,19 bis +2,07 Prozentpunkten. Es umfasst null. 10.000 Ziehungen ganzer Ereignisse mit Zurücklegen und Seed 3554. Marktphasen können seriell abhängig sein. Der Zeitraum war in Meridian bereits teilweise bekannt.

## BTC71–74 · Signal und Uhrzeit

Die Regel aus BTC02–10 verwendet BTC-USDT-Perpetuals um 00:00 UTC. Über allen 20 vorangegangenen Tageseröffnungen entsteht Long, unter allen Short. Vier Tage Mindestabstand. Genau ein Beobachtungsfenster von 15 Minuten. Die drei kleinsten richtungsbereinigten Renditedifferenzen gegenüber BTC sind lag, die übrigen strong. Bei Short bedeutet stark einen ausgeprägteren Rückgang. Die Aufteilung ist relativ, kein Beweis einer zeitverzögerten Reaktion. Bei Gleichstand entscheidet die Reihenfolge ETH, DOGE, SOL, STX, 1000PEPE, ALGO. Einstieg 00:20 Uhr, Ausstieg nach 72 Stunden.

Von 38 Terminen fällt der 26. Juni wegen fehlender Markpreisdaten im Haltefenster für alle Körbe aus. Er bleibt im Zeitplan und löst keine Ersatzauswahl aus. Für sechs Kontrakte fehlen je 288 Fünfminutenwerte. Diese Auslassung ist erst rückblickend bekannt und kann die Auswertung verzerren. Zwei der 37 auswertbaren Ausbrüche lagen nach 15 Minuten wieder innerhalb der Grenze. Das ist zu wenig für einen verlässlichen Filter. [Rückkehrdiagnose](back_inside.csv)

## BTC75–78 · Gemeinsame Margin und Ausführung

Je Vergleichskonto 1 % des aktuellen Kapitals als gesamte isolierte Modellmargin, gleich verteilt. 11 oder 22 Basispunkte je Seite inklusive angenommener Slippage. Historisches Funding nach Einstieg bis einschließlich Ausstieg zum Markpreis. BTC02–10 simuliert den vollständigen Verlust der jeweiligen Teilmargin, wenn die verbleibende Deckung einschließlich Kosten am ungünstigsten Markpreis auf höchstens 0,5 % des Positionswerts sinkt. Die [Börsenregeln](https://www.binance.com/en/support/faq/detail/360033525271) werden damit nur angenähert. Keine Garantie für Ausführung, Losgröße oder verfügbare Tiefe. hits zählt einzelne Kontrakte. side=0 umfasst beide Richtungen. Kein Handel auf OKX.

| Kontorendite, 11 bp je Seite | Nachzügler | Stärkere | Alle sechs |
|---|---:|---:|---:|
| 3× | −0,05 % | +0,89 % | +0,42 % |
| 5× | +0,10 % | +1,48 % | +0,79 % |
| 10× | −0,19 % | +2,83 % | +1,32 % |

Bei 3× entfielen auf die Nachzügler getrennt +0,11 % Long und −0,16 % Short. Die stärkere Hälfte erreichte +0,67 % Long und +0,22 % Short. Separate Wiederanlage je Teilmenge. [ALGO](symbol.csv) lag 21-mal in der schwächeren und 16-mal in der stärkeren Gruppe. Beide Mittelwerte waren negativ. Diese Analyse ist vom ALGO-120-Einzelsignal getrennt.

## BTC79–80 · Robustheit

Ohne den 20. August 2026 fällt der stärkere Korb bei allen drei Hebeln und beiden Kostenannahmen unter null. Bei 10× sind es −1,04 % statt +2,83 % im Basismodell, im Gesamtjahr 2025 lag derselbe Vergleich bei −4,02 %. 2025 hatte auch die spätere Auswahl des Universums beeinflusst. [Konzentration](concentration.csv) ist eine nachträgliche Diagnose. Kein neuer Favorit.

Im vollständigen Checkout mit Python 3.11+, pandas, NumPy und curl `sh research/btc71-80/run.sh`. Das lädt bei Bedarf 210 [geprüfte Archive](sources80.txt) und die 229 Archive der Vorstudie, prüft alle 18 Kontorenditen 2025 und erzeugt legs.csv für QT261–280. Fünf Tests. Optional check_break.py mit derselben Python-Umgebung und break_ref.py aus [Copilot #3558](https://github.com/Achi1984/meridian/pull/3558) Stand c0b6cbb26f1395b6fe1c8c780ba22581d0862c0b im PYTHONPATH. 1.000 künstliche Pfade und die tatsächlichen Signaltermine stimmen überein.
