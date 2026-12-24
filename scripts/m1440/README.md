# M14.36–40 · Marktphasen und Replikation

Vorabplan #2426, unabhängige Gegenrechnung #2427. Keine Ausführung im laufenden Handel. Die Stichproben enden spätestens im November 2026. Die bisherigen Ergebnisse waren bekannt.

## Reproduktion

Die Basisarchive wie in scripts/m1415 dokumentiert herunterladen. Danach in scripts/m1440 mit Python 3.11 oder neuer arbeiten.

    python archive.py
    python causes.py ../m1435 ../m1415/raw
    python trial40.py ../m1415/raw raw
    python paper40.py --replay ../m1415/raw
    python -m unittest discover
    python -m unittest discover -s check1440

Für die nachträgliche Gegenprobe cross.py aus einem eigenen leeren Unterverzeichnis aufrufen und dessen raw-Ordner als drittes Argument an contrast.py nach den beiden Pfaden von trial40.py übergeben. Die ursprünglichen Rohdaten bleiben getrennt. SHA256 des Hauptmanifests der 468 Zusatzarchive ist bc38a8fc0ffa88e840be5f8a29378d9639b8cda990aade9a009354c1d2337b7a.

## Definitionen

- causes.csv zerlegt den Unterschied zwischen vollständigem Konfliktveto und Basisportfolio nach Coin, Monat und BTC-Trend bei Einstieg. direct ist der Beitrag vermiedener Konflikttrades, replacement der nachrückender Trades, indirect der weiterer entfallener Trades. Die Gruppen sind deskriptiv. In concentration.csv wird der größte absolute Einzelbeitrag rechnerisch entfernt. mix.csv trennt Mengen- und Ergebniseffekte der direkten Konflikte. Die drei Zerlegungen sind alternative Perspektiven.
- results.csv simuliert die vollständige Entscheidung erneut. base handelt alle zulässigen Long-Einstiege. half halbiert bei gleichzeitigem Konflikt im gleichen Coin. veto sperrt ihn. regime sperrt ihn nur bei negativem BTC-Verlauf über 24 Stunden, berechnet aus den beiden abgeschlossenen Viertelstunden-Schlusskursen vor Einstieg und 96 Bars zuvor. prior sperrt nach einem Short-Trigger aus dem Fenster 15 bis 60 Minuten zuvor. either erfasst diesen oder einen gleichzeitigen Trigger. Die achtstündige Signaldistanz gilt je Richtung separat. Signale und Monatsränder wie M14.30. affected zählt betroffene Signale vor der Portfoliobegrenzung.
- Je Konto 5.000 USDT, davon 1.000 Reserve. Maximal vier Positionen zu je 1.000 USDT oder weniger bei Kapitalmangel, Korrelation ab 0,8 blockiert, identischer 4h/8h-Ausstieg. Funding laut Archiven, Ausführungskosten 7 bzw. 14 Basispunkte je Seite. dd_pct ist der maximale Rückgang des Portfoliowerts bei Bewertung alle 15 Minuten, einschließlich kalkulierter Schließkosten. ex5 zieht ohne erneute Kapitalverteilung die fünf besten ISO-Einstiegswochen der jeweiligen Variante ab. Kein Intrabar-, Liquidations- oder Orderbuchmodell.
- original enthält die bisher untersuchten zwölf Coins 2025 bis November 2026. earlier enthält BNB, BCH, DOT, ATOM, UNI und FIL von 2022 bis 2024. coverage.csv dokumentiert 214 von 216 vollständigen Coin-Monaten. FIL fehlt im Februar und April 2022 wegen unvollständiger oder inkonsistenter Kursdaten. Keine Auffüllung fehlender Kurse.
- paper40.py initialisiert drei voneinander getrennte Simulationskonten ausschließlich für die manuelle historische Probe. rehearsal.csv ist kein Vorwärtsergebnis. Es gibt keine automatische Ausführung, keinen externen Datenstrom und keine Orderverbindung.
- Die Zufallskontrolle in scripts/m1435 hält Funding wie der Portfolio-Replay bis zum Ausstieg im Positionswert. Die 10.000 Wiederholungen reproduzieren die ausgewiesenen Quantile und Trefferzahlen. Die Änderung betrifft ausschließlich die historische Kontrollrechnung.

## Nachträgliche Gegenproben und Ergebnis

contrast.csv hält jeweils entweder den Zeitraum oder das vorab festgelegte Universum konstant. missing.csv nennt alle Auslassungen. In der früheren Periode fehlen 62 von 432 Coin-Monaten der ursprünglichen zwölf Märkte, davon 53 ohne erforderliches Archiv und neun mit unvollständiger oder fehlerhafter Kursfolge. Bei den sechs zusätzlichen Märkten in der jüngeren Periode sind 138 von 138 Coin-Monaten verfügbar. Die wechselnde Verfügbarkeit begrenzt die Vergleichbarkeit. Der SHA256-Wert des zusätzlichen Manifests lautet a574a40c14891368b6eb09e9800d8d5de31afceb63e71a444035571fd2a216d7.

Bei 7 Basispunkten je Seite verlieren beide Körbe im Zeitraum 2022–2024 mit jeder getesteten Regel. Das vollständige Veto erzielt auf den sechs neuen Coins von 2025 bis November 2026 netto 931,12 USDT, davon 873,51 USDT im Jahr 2025. Ohne fünf beste Wochen verbleiben 83,69 USDT und bei gleichzeitig verdoppelten Kosten −151,73 USDT. Das Ergebnis belegt keine allgemeine zeitliche Stabilität. Der Papervergleich bleibt deaktiviert.
