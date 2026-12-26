# M19.23 · Preisreaktion nach einem isolierten Volumenschub

**Kein belastbarer Richtungsvorteil über den jeweiligen Gesamtzeitraum.** In 33 von 36 Gesamtauswertungen war die durchschnittliche absolute Bewegung nach einem Schub größer als bei normalem Volumen. Die durchschnittliche gerichtete Bruttorendite lag zwischen −6,24 und +3,70 Basispunkten. Selbst die stärkste Bewegung im Mittel blieb unter dem Modellansatz von rund 14 Basispunkten für Ein- und Ausstieg.

[Ergebnisse für beide Richtungen und alle Horizonte](shocks.csv)

| ENA, Binance Spot → OKX, 15 Minuten | Impulse | Brutto nach Impuls in bp | Kontrolle in bp | Differenz nach Tagesabgleich in bp | p nach Holm |
|---|---:|---:|---:|---:|---:|
| Oktober bis Dezember 2025 | 640 | −7,19 | −0,65 | −6,52 | 0,0144 |
| 2026 bis 20. Dezember | 2.886 | −2,24 | −0,19 | −1,98 | 1,0000 |
| Gesamt | 3.526 | −3,13 | −0,29 | −2,92 | 1,0000 |

Nur der erste Ausschnitt bestand die Korrektur. Mit 91 vergleichbaren Tagen umfasst er nur etwa drei volle 28-Tage-Blöcke. Der kleine p-Wert ist bei dieser kurzen Historie und begrenzten Zahl von Ziehungen unsicher. Im Folgezeitraum und in der Gesamtauswertung hielt der Befund der Korrektur nicht stand.

## Messung

ALGO und ETH ab 01.01.2024, ENA ab 01.10.2025 als erstem vollständig verfügbaren gemeinsamen OKX-Monat. Ende 20.12.2026 UTC einschließlich. OKX-Perpetuals gegen Binance Spot bzw. Binance USD-M-Perpetuals in beiden Richtungen. Der Impuls erfordert auf der Quellbörse mindestens das 1,5-Fache des Medians der 96 vorherigen Volumenwerte und auf der Zielbörse einen Wert unter ihrer eigenen Schwelle. Die Kontrolle umfasst normale Werte an beiden Börsen. Die Schlusskerze des Signals und die 96 Vergleichskerzen müssen auf beiden Seiten positives Volumen haben. Preisbeobachtungen ohne Zielvolumen in der Ein- oder Ausstiegskerze entfallen als nachträgliche Datenkontrolle.

Die Zielrendite reicht vom nächsten Eröffnungskurs bis zur Eröffnung 1, 4 bzw. 16 Viertelstunden später. Die Jahresgruppen enthalten nur innerhalb des Jahres begonnene und abgeschlossene Beobachtungen. Die Gesamtauswertung schließt Jahreswechsel ein. Die Ereignisse können sich überschneiden. Weder Kapitaleinsatz noch Ausführbarkeit, Gebühren oder Funding werden simuliert. Ein Basispunkt entspricht 0,01 Prozentpunkten.

## Vergleich und Unsicherheit

Die Rohmittel gewichten jedes Ereignis gleich. Für paired_bp wird je UTC-Einstiegstag die mittlere Zielrendite nach einem Impuls abzüglich des Kontrollmittels berechnet. Tage mit beiden Gruppen zählen gleich viel. Das gleicht Tagesunterschiede aus, nicht die Uhrzeit oder andere gemeinsame Marktimpulse. 20.000 zirkuläre Blockstichproben zu 28 Kalendertagen, Startwert 2615. Tage ohne Paar erhalten Gewicht null. low_bp und high_bp sind unbereinigte 95-%-Perzentilgrenzen. Der zweiseitige p-Wert basiert auf zentrierten Wiederholungen mit Plus-eins-Korrektur. Holm umfasst 144 geplante Vergleiche, davon 132 auswertbar. Für die zwölf fehlenden ENA-Vergleiche 2024 wird zur Korrektur p = 1 gesetzt. Absolute Bewegungen dienen nur zur Beschreibung.

Aus diesem Ordner mit Python 3.12 und NumPy 2.3 vor der Wiener Jahressperre ausführen. Die Eingaben entstehen im OKX- und Binance-Abruf von M19.19–28.

```sh
python -B -m unittest -q
python -B shocks.py /tmp/m193
```
