# TTF121–150 | Wo TTF95 verliert

[Vorabplan #3847](https://github.com/Achi1984/meridian/issues/3847) auf #3844. Alle Jahre 2022–2026 wurden bereits zur Entwicklung genutzt. Vier getrennte Varianten, keine Kombination und keine Schwellenwertsuche. Keine Freigabe.

## TTF121–125 · Verlustrechnung

Vom Tageshoch der Schlusswertkurve am 13.08.2025 mit 4.105,31 USDT bis 14.11.2026 mit 2.951,90 USDT verlor TTF95 in 458 Tagen 1.153,41 USDT. Das Hoch war Ende 2026 noch nicht zurückgewonnen.

| Beitrag | USDT |
|---|---:|
| BTC | −790,24 |
| ADA | −260,62 |
| SOL | −112,60 |
| BNB | −10,03 |
| XRP | 0,00 |
| ETH | +64,54 |
| Ausführungskosten | −44,45 |

Die Kursbeiträge verwenden die alten Stückzahlen bis zum Ausführungspreis und die neuen bis zum Schluss. Die Kosten umfassen Käufe und Verkäufe. Netto entstanden −437,46 USDT in breiten Aufwärtswochen, −361,19 in schwachen Aufwärtswochen, −348,60 in Erholungswochen und −6,15 im Cash-Modus. Der Tag des Wechsels inklusive Kurslücke und Gebühren zählt zur neuen Wochenphase. −1.078,18 USDT entfielen auf Wochen ohne Funding/OI-Warnung, −75,23 auf Wochen mit Warnung. Diese Summen hängen auch von Dauer und Kapitaleinsatz ab. Die Phasen- und Warnungssummen sind alternative Aufteilungen desselben Verlusts.

## TTF126–145 · Getrennte Schutzregeln

TTF95, Start 1000 USDT ohne Hebel, Rest unverzinst. Identische TTF30-Ziele, TTF70 am Montag und TTF40 unter der Woche. Signale nur aus abgeschlossenen Tagen, Ausführung zum folgenden UTC-Open. Wöchentlicher Reset, Schlussverkauf am letzten Tagesende.

- TTF130 kauft einmal nur den Erlös des unterwöchigen Teilverkaufs inklusive Kaufkosten zurück, sobald BTC über sieben Tage positiv und die Marktbreite gegenüber sieben Tagen zuvor mindestens gleich hoch ist. Die Wochenreduktion bleibt.
- TTF135 bleibt in Cash, wenn BTC am Sonntag unter dem 200-Tage-Mittel schließt und das Mittel niedriger als 28 Tage zuvor liegt. 22 sonst investierte Wochen entfallen.
- TTF140 lässt den Altanteil bei schwächerer Siebentagesrendite als BTC aus oder verkauft ihn bis zum nächsten Montag. Bei gleichzeitiger Divergenz wird der Rest halbiert.
- TTF145 halbiert nach zwei strikt negativen Wochen der eigenen Nettokurve die nächste Zielquote. Vergleich der letzten drei Sonntagsschlusswerte, 34 Reduktionen.

| Regel | Ende USDT | Maximaler Rückgang | 21 bp | 21 bp + 1 h | 21 bp + 24 h |
|---|---:|---:|---:|---:|---:|
| TTF95 | 2976,43 | −28,10 % | 2688,05 | 2669,58 | 2560,57 |
| TTF130 | 2781,27 | −27,39 % | 2484,50 | 2489,20 | 2437,14 |
| TTF135 | 3155,56 | −26,39 % | 2879,62 | 2873,00 | 2661,94 |
| TTF140 | 2026,04 | −30,08 % | 1837,32 | 1839,15 | 1918,77 |
| TTF145 | 2643,52 | −25,85 % | 2469,10 | 2401,09 | 2432,37 |

## TTF146–150 · Belastbarkeit

Erste zwei Kennzahlen bei 7 Basispunkten je Seite. 96 Binance-Spot-Monatsarchive für den Einstundentest. Die jeweiligen 00-Uhr-Opens wurden gegen die Cubrik-Tagesopens abgeglichen. Der 01-Uhr-Open und der nächste Tages-Open sind Modellpreise. Keine Prüfung handelbarer Orderbuchtiefe. Der verzögerte Lauf verschiebt alle Entscheidungen um einen Tag. Die Verlustserie verwendet weiterhin tatsächlich bekannte Sonntagsschlusswerte.

TTF135 verliert im ursprünglichen Rückgangszeitraum 20,71 %. Sein eigener größter Rückgang verschiebt sich auf 31.03.–02.10.2024, aufgeholt am 22.11.2024. Im Nachvergleich 2023–2025 erzielt TTF135 +264,92 % gegen +315,03 % bei TTF95. Ohne den Renditefaktor 2022 bleiben 3155,56 gegen 3254,71 USDT, ohne 2026 bleiben 3649,18 gegen 3795,49 USDT. Dies ist eine nachträgliche Zerlegung der Jahresfaktoren ohne erneute Signalerzeugung. Kein unabhängiger Nachweis. Das 20-%-Ziel bleibt verfehlt.

## Reproduktion

Im Verzeichnis research/ttf150 mit Python 3.11+ laufen `python -m unittest` und `python audit.py` ohne externe Daten. Für den vollständigen Lauf sechs Cubrik-Spot-CSV gemäß ../ttf30 in data/ bereitstellen und `python study150.py` mit curl ausführen. Rohdaten sind extern. Die Vorgängerjournale und Spot-Hashes werden geprüft. results.json enthält alle 20 Rechnungen, daily.csv alle fünf Schlusswertkurven bei 7 bp. ledger.csv und legs.csv enthalten die TTF95-Zerlegung. Unabhängige Bisektion bestätigte Hoch, Tief und Coin-Beiträge. Copilot #3853 bestätigte alle 1705 Positionsbeiträge bis auf Rundung. Claude-Auftrag #3850 separat.
