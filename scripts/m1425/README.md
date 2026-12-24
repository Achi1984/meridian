# M14.21–25 · Rotation und Gegenposition

Vorabplan #2417, unabhängige Gegenrechnung #2418. Forschungszweig auf #2416. 871 bereits bekannte Long-Signale, zwölf Märkte, Januar 2025 bis November 2026. Nur historische Diagnose. Kein Zugriff auf 2027, kein Betriebseingriff, keine Freigabe.

## Reproduktion

Im Ordner scripts/m1415 mit python fetch.py die Basisarchive wie in #2413 anlegen. Im Ordner scripts/m1425 die folgenden Befehle ausführen. caps.csv ist eingefroren. Für eine neue Erhebung caps.py in einer separaten Kopie ausführen. Der Parser folgt scripts/lab114/cap114.py. SHA256 des Zusatzmanifests ist 1ea84113e21569a3b9249d3c2c0c85c3557a1d5a4a16b51ac4bb42d7f500347b.

    python download.py
    python rotation.py ../m1415/raw raw
    python reserve.py ../m1415/raw events.csv
    python pair.py ../m1415/raw raw ../m1420/weeks.csv
    python control.py ../m1415/raw events.csv
    python -m unittest discover
    python -m unittest discover -s check1425

## Leseschlüssel

- caps.csv enthält 102 historische CoinMarketCap-Sonntage mit Datum, BTC- und Top-100-Kapitalisierung in USD. dom misst den BTC-Anteil im damaligen Top-100-Korb. delta ist die Wochenänderung in Prozentpunkten. Verwendet wird der letzte Sonntag mit mindestens zwei Kalendertagen Abstand in UTC. Der Korb kann sich ändern. Historische Datenrevisionen bleiben möglich.
- rotation.csv enthält Mediane pro Einstieg. eth ist die relative ETH/BTC-Veränderung über 24h in Prozent aus den USD-M-Kursen. rotation zählt, wie viele der zwölf Coins BTC über 24h schlagen. Mindestens zwei Kriterien ergeben off=1 in events.csv (offensiv). BTC-Anteil fällt, ETH/BTC steigt, mindestens acht Coins schlagen BTC. Fehlende Messungen würden die Umschaltung ausschließen. Alle 871 Fälle sind abgedeckt. Top5 bezeichnet die besten ISO-Einstiegswochen der unbeschränkten Long-Referenz. Das Ergebnis der Woche geht nie in die Entscheidung ein.
- sides.csv summiert jeweils 1.000 USDT pro Signal ohne Kapitalgrenze. L4/S4 halten vier Stunden. Long/Short verlängern auf acht Stunden bei günstigem Kurs gegenüber Einstieg und gegenüber der dritten Stunde. S_common verwendet dieselben Ausstiegszeiten wie Long und dient nur der Zerlegung. Alle Ergebnisse nach signiertem Funding und 7 bp je Seite, stress bei 14 bp. Die Umkehr eines Long-Signals testet keine eigenständige Short-Auswahl.
- reserve.csv startet pro Variante mit 5.000 USDT einschließlich 1.000 USDT unberührter Reserve. Maximal vier Positionen, 1.000 USDT nominal, Begrenzung auf verfügbare Mittel inklusive Einstiegsgebühr. Alphabetische Priorität, Sperre ab 0,8 Korrelation der Kursrenditen über 96 abgeschlossene Viertelstunden, unabhängig von der Handelsrichtung. Bewertung alle 15 Minuten inklusive kalkulierter Ausstiegsgebühr. Keine Intrabar-Liquidations-, Mindestlot- oder Orderbuchsimulation. scaled_long halbiert defensiv, switch wechselt defensiv auf Short. ex5 zieht die fünf besten Einstiegswochen je Variante ohne Neusimulation ab.
- control.csv ist eine nachträgliche Kontrollrechnung mit konstantem durchschnittlichem Einsatz der abgestuften Strategie. Sie dient nur dem Vergleich der Positionsgrößen und war nicht vorab handelbar.
- pair.csv prüft jeden UTC-Tag den relativen Vortagesgewinner von ETH und BTC long und den Verlierer short, je 500 USDT, täglicher vollständiger Wechsel samt Kosten. Bezug für Wochenkorrelation und Verlustwochen ist die unbeschränkte Long-Referenz aus #2414. Jahreskorrelationen lassen geteilte Kalenderwochen aus.

## Schlussfolgerung

Die defensive Halbierung reduziert den maximalen Rückgang auch im Vergleich zu konstant 730,43 USDT Einsatz. Die Umschaltung auf Short und das separate ETH/BTC-Paar verlieren nach Kosten. Keine Portfoliovariante bleibt ohne die fünf besten Wochen positiv. Die historische Auswertung ist explorativ.
