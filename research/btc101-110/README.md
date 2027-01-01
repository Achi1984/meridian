# BTC101–110 · Rückkehr nach Ausbruch und OI-Abbau

[Vorabfestlegung #3575](https://github.com/Achi1984/meridian/issues/3575) · [Einzelfälle](labels.csv) · [Gruppen](groups.csv) · [Liquidationsfenster](clusters.csv)

**Entscheidung** · Kein zusätzlicher Filter. Die Richtung der Unterschiede wechselt zwischen den Jahren. Die Historie wurde bereits ausgewertet. Alle Ergebnisse sind beschreibend.

## BTC101–105 · Früher Rückfall und später Fehlausbruch

Wie BTC81–90 gilt die Grenze aus den vorherigen 20 BTC-Tageseröffnungen. back15 bedeutet, dass die Eröffnung um 00:15 UTC auf oder wieder innerhalb der Grenze liegt. down verlangt strikt weniger offene Kontrakte als um 00:05. failed72 misst die Rückkehr zur oder hinter die Grenze am dritten Folgetag um 00:00. Zwischenzeitliche Berührungen zählen nicht. Dieses spätere Ergebnis dient nur der Auswertung. Die historische Verfügbarkeit vor 00:20 bleibt angenommen.

| Zeitraum | Fehlschläge bei OI-Abbau | Sonstige | Fehlschläge nach frühem Rückfall |
|---|---:|---:|---:|
| 2024 | 9/25 | 6/22 | 1/2 |
| 2025 | 9/14 | 9/23 | 2/2 |
| Januar–November 2026 | 2/16 | 9/21 | 0/2 |

Alle 122 BTC-Ereignisse sind enthalten. Die Tabelle verwendet die 121 mit auswertbarem Altcoin-Korb. Der 26.06.2026 ergänzt bei reiner BTC-Betrachtung einen weiteren Fall ohne OI-Abbau und ohne Fehlschlag. Nur drei der 44 späteren Fehlschläge waren schon nach 15 Minuten zurück. Sechs frühe Rückfälle reichen für keine Umkehrthese.

## BTC106–110 · Meldungshäufungen

35 öffentliche BTCUSDT-Tagesdateien von Tardis, jeweils Monatserster Januar 2024 bis November 2026. Nur Meldungen mit Börsenzeit und Datenanbieter-Empfang im Intervall [00:00,00:15) UTC. Je Seite mindestens drei verschiedene Börsensekunden innerhalb 60 Sekunden. Ein solcher Cluster belegt keine Kausalkette und kein vollständiges Liquidationsvolumen. Leere Fenster bleiben in cluster leer. Die übrigen Tage wurden nicht interpoliert.

23 von 35 Fenstern enthielten Cluster, drei hatten keine Meldung. Nur drei Fenster fallen auf Signale, alle Short mit OI-Abbau. Am 01.08.2025 gab es maximal 30 Verkaufssekunden, der Ausbruch hielt. Am 01.07.2026 gab es vier Kaufsekunden, der Ausbruch scheiterte. Am 01.05.2024 scheiterte er ohne beobachteten Cluster. Kein Einfluss auf Kelly. Die anderen 32 Fenster sind keine nach Marktphase abgeglichene Kontrollgruppe.

## Reproduktion

Im Paket auf dem Branch von #3573 mit Python 3.11+ und curl. Datenquellen stehen in fetch110.py und ../btc91-100/README.md.

```sh
python fetch110.py
python audit110.py
python -m unittest
```

Optional check110.py mit burst_ref.py aus [Copilot #3579](https://github.com/Achi1984/meridian/pull/3579) Stand 2565fddbe25668de2219b4c0e590c6046903d648 im PYTHONPATH. 70 Seitenfenster und 1.000 synthetische Listen stimmten überein.
