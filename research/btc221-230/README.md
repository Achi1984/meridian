# BTC221–230 · Was ein Tag Verzögerung tatsächlich prüft

Vorab #3710 auf #3708. Von 767 BTC20-positiven Terminen ändert ein Tag ältere BTC-Information acht Entscheidungen. Alle acht entfallen, sechs davon am 14.01.2023, je eine am 25.09.2024 und 20.08.2026. Nur drei Umschalttage sind betroffen. Ähnliche Erträge in beiden Rechnungen sind daher wenig aussagekräftig. 2022 filtern beide alle 173 Termine aus.

BTC221–224 laden 66 BTC-Monatsarchive über die in BTC220 festgehaltenen SHA256-Werte und prüfen die UTC-Tagesachse. Der ursprüngliche Kalender bleibt erhalten. Letzte Tageseröffnung strikt vor Signal verglichen mit dem Mittel der letzten 200 einschließlich dieser Eröffnung. lag verschiebt beide Seiten einen Tag zurück. Der Einstieg bleibt eine Minute nach Signal. Keine Suche nach einem anderen Zeitraum.

BTC225–228 liefern calendar.csv und coverage.csv nach Symbol und Jahr, Januar bis November. days zählt unterschiedliche BTC-Referenztage. nov.csv enthält ALGO 120 zu den 20 Terminen vom 1. bis 8. November 2022. Eröffnungen zum Ein- und Ausstieg aus geprüften Minutenkerzen. paid ist die Summe der Fundingraten mal jeweiliger Eröffnung pro Einheit nach Einstieg bis einschließlich Ausstieg. BTC210 liefert die beiden weiteren Archivprüfsummen. Kein Wiederauffüllen ausgefilterter Termine.

BTC229–230. Copilot #3714 bei 8bb5270c bestätigt alle 767 Paare mit rationaler Arithmetik. Zwei lokale Tests, fünf Referenztests und bytegleiche CSV-Wiederholung. Verwertung in #3711. Keine Aktivierung.

Python 3.11+, pandas und curl. Erster Lauf lädt öffentliche Archive von Binance USD-M. Ab Branchwurzel ausführen.

```sh
cd research/btc221-230
python check230.py
python -m unittest
```

Optional mit lag_ref.py aus #3714 im Python-Pfad prüfen über `python -c 'from check230 import run; from lag_ref import flags; print(run(flags))'`.
