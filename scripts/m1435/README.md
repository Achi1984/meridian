# M14.31–35 · Konfliktfilter

Vorabplan #2423, Gegenrechnung #2424, Basis #2422. Rein historische Prüfung auf bekannten Daten. Zwölf USD-M-Märkte von Januar 2025 bis November 2026. Keine Berührung von 2027, keine laufenden Konten oder Aufträge.

## Reproduktion

Mit python fetch.py in scripts/m1415 die Archive laden. Manifest wie in M14.15. Dann in scripts/m1435 ausführen.

    python study35.py ../m1415/raw
    python random35.py cache.json
    python robust35.py
    python -m unittest discover
    python -m unittest discover -s check1435

cache.json ist ein lokal generiertes Hilfsformat für die Zufallskontrollen. Die Eingangsprüfung reproduziert 871 Long-Signale, 272 Konflikte, 919,66 USDT Referenzertrag sowie 1.756,94 USDT Long-Anteil aus dem früheren gemischten Konto.

## Vergleich

- accounts.csv führt je Variante und Kostensatz ein eigenes simuliertes Konto. 5.000 USDT inklusive 1.000 Reserve, vier Plätze, 1.000 je Position, maximal verfügbares Kapital abzüglich Einstiegsgebühr, Sperre ab 0,8 Korrelation. Der bestehende Ausstieg nach vier oder acht Stunden bleibt unverändert. Bewertung alle 15 Minuten, keine Intrabar- oder Mindestlotmodellierung. 7 bzw. 14 Basispunkte je Seite plus Funding. ex5 zieht ohne erneute Kapitalverteilung die fünf besten ISO-Einstiegswochen der jeweiligen Variante ab.
- base ist die Long-Referenz. veto sperrt einen Einstieg bei zeitgleichem Short-Signal im selben Coin aus M14.27. half halbiert dann den Einsatz. Nur mixed simuliert zusätzlich echte Short-Positionen im Modell und dient dem Abgleich mit M14.30. Bei 7 bp verbessert das Veto das Netto um 603,78 USDT. 2025 beträgt der Unterschied +727,15, 2026 bis November −123,37 USDT.
- conflicts.csv enthält alle Konflikte, groups.csv deren Summen. 2025.csv und 2026.csv zeigen den Status aller Long-Signale zur UTC-Einstiegssekunde bei 7 bp. net_1000 ist das hypothetische Ergebnis zum vollen Einsatz, auch bei Ablehnung. Von 272 Konflikten blockierte die Basis 94 wegen Korrelation und vier wegen Kapazität. Die übrigen 174 kosteten netto 460,01 USDT. Ein zusätzlicher ENA-Verlust von 31,00 USDT entfiel, weil andere Positionen die Korrelation veränderten. 27 zuvor korrelationsgesperrte und zwei kapazitätsgesperrte Trades rückten nach und erzielten zusammen 112,77 USDT.
- attribution.csv zerlegt die Veränderung ausschließlich der Long-Ergebnisse. Beim Schritt von veto auf mixed fielen 138 Long-Trades aus (56 Korrelation, 50 Kapazität, 32 derselbe Coin bereits belegt). Drei kamen hinzu. Gemeinsame Positionen wurden teilweise kleiner. Die zusätzlichen 233,50 USDT im Long-Anteil sind vom Short-Verlust von 4.289,09 USDT getrennt zu betrachten.
- random.csv vergleicht bei 7 bp mit zweimal 5.000 zufälligen Ausschlüssen von je 272 Signalen, einmal gleichverteilt und einmal mit gleicher Zahl je Coin und Monat. Die Anzahl tatsächlicher Ausführungen kann variieren. share_ge gibt den Anteil mindestens gleich guter Konten an. Keine unabhängige Bestätigung oder Korrektur für frühere Varianten.
- weeks.csv enthält Wochen mit Buchungen. robust.csv ergänzt nachträglich 10.000 zirkuläre Stichproben mit Vierwochenblöcken über 101 Kalenderwochen einschließlich Nullwochen. Der 95-Prozent-Perzentilbereich der gepaarten Verbesserung schließt null ein. Diese Prüfung der zeitlichen Unsicherheit beantwortet eine andere Frage als die Auswahl zufällig gestrichener Signale.

## Urteil

Der Filter ist ein Forschungskandidat. Für die verkürzte Periode 2026 schnitt die Basis besser ab. Auch der Filter bleibt ohne seine fünf besten Wochen negativ. Keine Übernahme in laufende Strategien.
