# BTC171–180 · ALGO 120 in drei Zeitfenstern

Festlegung #3655. Rein historische Prüfung. Die zusätzliche Historie ist zeitlich getrennt, aber im Projekt teilweise bereits untersucht. Kein unabhängiger Vorwärtsnachweis. Der BTC-Filter hat keinen stabilen Vorteil. Maker liegt im Modell in allen drei Fenstern über direkter Ausführung, doch 2025 bleibt mit Filter negativ.

| Januar–November | Alle Maker | BTC positiv direkt | BTC positiv Maker | Maker mit Filter, doppelte Kosten | Gefiltert ohne drei beste Maker-Trades |
|---|---:|---:|---:|---:|---:|
|2024|415,85|23,76|181,62|86,03|−97,38|
|2025|31,42|−230,49|−6,05|−71,79|−305,57|
|2026|−97,80|176,71|255,35|211,94|14,04|

USDT summiert bei je 1.000 Nominal ohne Wiederanlage. Unterschiedliche Zahl an Gelegenheiten. 2026 entfallen 229,12 auf September, davon 193,23 auf den 28. September. Ohne September bleiben 26,22 bzw. −3,52 bei doppelten Kosten. Der Monat wurde bereits im Vorlauf identifiziert. Die Auslassungen sind Diagnosen und keine neuen Handelsregeln.

## Vorgehen

- BTC171–173 prüfen 106 Binance USD-M Monatsarchive gegen veröffentlichte Prüfsummen und pins.txt. ALGOUSDT Minuten auf UTC-Viertelstunden, BTCUSDT Tageseröffnungen, Funding nach QT161. November/Dezember als BTC-Vorlauf, ALGO ab Dezember. Gleiche Monate in allen Jahren. BTC20-Regel aus btc11-20/follow.py mit 96 vorherigen Volumenwerten, acht Viertelstunden Sperre und unverändertem Puffer am Ende. Kein Ersatzsignal. 14.01.2025 15:01 UTC hatte kein Einstiegsvolumen und entfällt vor dem Vergleich beider Arme.
- BTC174–176 übernehmen die letzte strikte Ausbruchsrichtung der BTC-Eröffnung aus den vorigen 20 Tageseröffnungen ab Dezember. Bei Gleichzeitigkeit zählt nur der vorherige Zustand. Kauf eine Minute nach Signal direkt oder Limit 2 bp darunter, Tick 0,00001 nach unten gerundet. Nur striktes Durchhandeln in derselben Minute, kein Nachkauf. Aktiver Ausstieg 120 Minuten später. Kosten aktiv 7 und passiv 2 bp, zusätzlich verdoppelt, plus Funding je Stück aus gerundeten Zeitpunkten und Open. Kein Nachweis der Warteschlange.
- BTC177–180 zeigen in totals.csv entgangene positive und vermiedene negative Direktgeschäfte als positive Beträge, in months.csv alle 132 Monatsauslassungen und in signals.csv die Einzelbeträge. Copilot #3659 prüfte mit unabhängiger Referenz alle Auslassungssummen. Kontrolllauf 2026 deckt sich mit BTC160 einschließlich Zustand, Limit und beider Nettoergebnisse. Einzelne Märkte, überlappende Vergleiche und bereits untersuchte Daten erlauben keine Auswahl des besten Jahres.

## Reproduktion

Vom Branch aus mit Python 3.11+, pandas, numpy und curl. Erster Lauf lädt öffentliche Archive. Keine Zugangsdaten.

```sh
cd research/btc171-180
python periods.py
python -m unittest
```

Mit month_ref.py aus #3659 im Python-Pfad optional `python -c 'from periods import run; from month_ref import omit; run(omit)'`.
