# M13.34 · Gegenrechnung für das gemeinsame Konto aus #2355

Die unabhängige Implementierung reproduziert alle 514 Buchungen beider Kostenszenarien. Die Konzentration auf wenige Wochen bleibt bestehen. Für beide Szenarien fällt das Ergebnis unter null, wenn die fünf stärksten Einstiegswochen herausgerechnet werden. Das ist eine nachträgliche Sensitivitätsrechnung bei unveränderten Positionsgrößen.

| Kosten je Seite | Netto USDT | Max. Drawdown | Max. Margin USDT | Ohne fünf beste Wochen USDT |
|---|---:|---:|---:|---:|
| 10 bp | 92,6281 | 6,9839 % | 102,2255 | −26,5842 |
| 20 bp | 66,5864 | 7,3506 % | 97,6055 | −48,0252 |

Das Startkonto beträgt 1.000 USDT. Je Lauf wurden 114 Shorts und 143 Longs aufgenommen. 96 Positionen hatten einen Teilverkauf oder Teilrückkauf. 58 Verluste überstiegen das anfänglich geplante Risiko. Gleichzeitige Positionen blieben bei höchstens drei. 50 Signale scheiterten an der Belegung, 27 an der Korrelation und eines an fehlenden Korrelationsdaten.

## Ablauf

Im Verzeichnis registry mit Python ab 3.10 und NumPy ausführen.

    python -B -m unittest test_rebuild
    python -B rebuild.py /pfad/zum/eingabeverzeichnis

Die fünf synthetischen Tests prüfen Zeitgrenze, Funding und Teilverkauf, Short-Kurslücke und Stoppvorrang, Risikobudget und Abweichungserkennung. Die Gegenrechnung liest nur historische Dateien. Die Eingaben sind events2329.csv für Listingkalender, days0–7.csv für Tageskurse, dyn/raw0–7.gz und extra0–7.jsonl für Shorts sowie neighbor0–7.gz und neighbor_extra0–7.gz für Longs. Das Zeitfenster reicht vom 1. Dezember 2021 bis vor den 1. Dezember 2026 einschließlich der Haltedauer. 2027 bleibt reserviert.

Tag 60 bei BTC unter −5 % und Tag 90 bei BTC über +5 % ergeben aus den Opens von D−31 und D−1 insgesamt 168 Short- und 176 Long-Kandidaten. Für sechs Shorts fehlen Minutenpfade im Bestand. Bei MUSDT und RIVERUSDT fehlen lückenlose Fundingdaten und bei 币安人生USDT ein gültiger Funding-Markpreis für den Long. Es bleiben 335 auswertbare Signale.

Der Code importiert keine bisherige Meridian-Engine. Er berechnet die Stopps aus 14 abgeschlossenen Tagesrenditen und erzeugt aus den Minutenbars Zahlungsreihen inklusive Teilgewinn, Funding und Ausstiegsgebühr. Das Portfolio addiert diese Reihen tageweise und prüft das Risiko minutengenau. Bei einer Kontosperre bricht die Gegenrechnung ab. In diesen beiden Läufen trat keine auf.

Erst nach der Berechnung werden die Buchungen über Einstiegstag und Symbol mit validation/full10.csv bzw. full20.csv abgeglichen. Zeiten, Richtung und Ausstiegsgrund sowie Größen, Planrisiko, Gebühren, Funding und Netto müssen stimmen. Die modellierten Ausführungspreise werden indirekt über die Buchungen geprüft. Für die Kennzahlen dient neighbors/trials.csv als Referenz. Die absolute numerische Toleranz beträgt 0,0000001.

Die Gegenrechnung kennt die ursprünglichen Regeln und verwendet dieselben Eingangsdaten. Die Auswahl der gespeicherten Minutenpfade, die Listinghistorie und die tatsächliche Ausführbarkeit bleiben externe Annahmen. Es wurden weder neue Strategien getestet noch laufende Systeme angebunden.
