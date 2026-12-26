# M18.01–10 · Marktfrüherkennung

Isolierte historische Forschung zu #2544. Keine Aktivierung. Offener Gegenentwurf #2549 von Claude, Commit 0be90847f119c08b70aae3b5a71d358cf20f0cbc. Stand 26.12.2026.

## Entscheidung

Keine Freigabe. Die historisch besten Short-Einstiegswochen waren im Mittel durch geringe Marktbreite geprägt. Die kombinierte Short-Regel verschlechterte beide Konten. Der Long-Filter verringerte die Verluste, blieb aber negativ. Die Short-Basis ohne Richtungsvorgabe erzielte +76,89 und +71,81 USDT. Nach Entnahme der fünf besten Wochen verblieben −63,22 und −83,24 USDT. Bekannte Daten, keine unabhängige Bestätigung.

## Reproduktion der Inferenz

Ab dem 01.01.2027 in Europe/Vienna gilt die Auswertungssperre. Vor jedem Zugriff Datum kontrollieren. Für die isolierte Wiederholung aus diesem Ordner unter Python 3.12 mit NumPy und pandas reichen die beiden Wochenmatrizen und tests.csv.

    python -m unittest -v
    OPENBLAS_NUM_THREADS=2 python verify.py

matrix0 und matrix1 enthalten je Woche und Kontrast vier Größen. Bei signal stehen für erfüllte und nicht erfüllte Bedingungen je Nettosumme und Anzahl, bei account je Netto der Einstiegswoche und Eins für die Variante und die Basis. Nullwerte für Wochen ohne Buchungen, kein Auffüllen unbekannter Merkmale. Die Matrizen erlauben alle 48 Blocktests ohne Roharchive. 100.000 zirkuläre Ziehungen zu vier Wochen, gemeinsames Ziehen der Spalten, Seed 1801 bzw. 1802. Zentriert, zweiseitig, plus eins. Unter zehn belegten Wochen pro Gruppe oder 99 Prozent gültigen Ziehungen gilt p=1. Holm über 48 Werte. Keine weiteren bestätigenden Tests. Punktweise 95-Prozent-Intervalle. Kein erneutes Durchlaufen des pfadabhängigen Kontos in jeder Bootstrap-Stichprobe.

## Daten und Grenzen

* M13.44, Binance USD-M. Mindestens 20 Prozent Verlust über 30 Tage. Historischer Top-200-Korb nach USDT-Umsatz an D−8 bis D−2, bisherige Ausschlüsse, sechs Tage Abstand pro Symbol vor Beschränkung auf Rang 31–200. 15.127 von 16.568 Signalen. 1.290 ohne Betahistorie der Vorgängerstudie und 151 unvollständige Fälle entfallen. Später delistete Coins enthalten. Ausgelaufene Serien sind kein Beweis für Delistings. Bedingung eines vollständigen 120-Stunden-Verlaufs kann Delistings untergewichten.
* 01.12.2021–25.12.2023 sowie 01.01.2024–24.11.2026. Eingangsdaten für die Merkmale bis D−1 00 UTC für Einstieg D 00 UTC. Historische Marktzeit, keine Garantie der damaligen Systemverfügbarkeit. B positive 24h-Renditen / gültige Korbmitglieder. V Median aus USDT-Umsatz D−2 relativ zum coinweisen Median D−22 bis D−3. R Veränderung des Altcoin-Anteils am Umsatz einschließlich BTC/ETH für denselben Tageskorb. Kein direkter Kapitalfluss. C und E sind BTC- und ETH-Renditen über 24h, E>C relative Führung. F letzte gezahlte Rate bis Stichtag, maximal acht Stunden alt. O 24h-Änderung der Kontraktzahl, nur verfügbare Paare. Tests der Merkmale jeweils positiv gegen Rest, B über 50 Prozent und V über eins.
* direction bei Long B>0,5, E>C, R>0, bei Short umgekehrt. keep verhindert neue Einstiege bei V>1 und gegenläufigen BTC- und ETH-Vorzeichen. Bestand bleibt offen. Kein Kombinieren. Primärregeln vor Auswertung festgehalten. Der Vorabplan präzisiert den Nenner des Umsatzquotienten nicht. sensitivity.csv ist eine separate Sensitivität zum 20-Tage-Mittel der Claude-Referenz. 287 der 15.127 Pausenentscheidungen ändern sich. Keine Neuauswahl.
* account_results.csv je 1.000 USDT, alphabetisch, 3 Plätze, höchstens 100 Nominal, 50 Prozent Margin. 0,5 Prozent Stopprisiko je Position, maximal 1,5 Prozent. Korrelation absolut ab 0,70 oder unbekannt blockiert. Halbes/Viertelrisiko ab 5/10 Prozent Rückgang. Tagesstopp 3 Prozent, Gesamtstopp 15 Prozent. M13.44-Minutenpfade mit Funding, maximal 120h, Stop bei doppelter 14-Tage-Volatilität begrenzt auf 8 bis 30 Prozent, halber Teilgewinn bei einem Stoppabstand mit verzögerter Ausführung und nachgezogener Sicherung. Pro Seite 10 bp plus Spread- und Volumeneffekt. Kostendopplung inklusive dieser Effekte ohne Fundingverdoppelung. Entnahme der fünf besten positiven Einstiegswochen und zehn größten Gewinne nachträglich, gemeinsam als Vereinigung ohne Neubelegung.
* block 0 früh, 1 spät. s −1 Short, 1 Long. rule 0 Basis, 1 Richtung, 2 Pause. dd als Anteil, PnL in USDT. Signalrenditen und Anteile dezimal. segments.csv deskriptiv je Signal, band 0–3 für 31–50, 51–100, 101–150, 151–200. phase 1 Bulle ab BTC +10 Prozent, 2 Bär bis −10 Prozent, 3 seitwärts über 30 Tage. tails.csv enthält gleich gewichtete Mittel der wöchentlichen Einstiegsmerkmale. Extremwochen nachträglich sortiert. Bei OI zählt oi_n tatsächlich gemessene Einstiege, schwach besetzte Werte sind keine Evidenz.
* M15.70 / M15.71 separat, je 195 historische Bybit-Buchungen auf Tagesebene aus #2521, Commit 8231cd656381e705ec17ac586319fb4553c79b5d, scripts/m1594/ledger_70.csv und ledger_71.csv. Vier Plätze, 250 USDT je Buchung, Fundingpauschalen. Zweite Periode bis Dezember 2025. Binance dient nur als Marktumfeld. Doppelte Kosten laut publiziertem results.csv +280,30 bzw. +391,07 USDT insgesamt, kein eigener Rohdaten-Replay. #2538 bleibt offen.
* liquidations.csv enthält ausschließlich deskriptive Tages-Rangkorrelationen von BTC/ETH-Liquidationsmeldungen bei Tardis mit L und S. Stichprobe jeweils erster Monatstag, Zeit und Empfang vor D−1, Einstieg D am Dritten. Zwei unbrauchbare Paare durch Nullpreise, 536 passende Ereignisse an 44 Tagen. Kein Schluss auf andere Kalendertage. Osiris #2541, #2543 ohne historisches Empfangsarchiv, keine Fortschreibung heutiger Daten.

## Vollständiger lokaler Rechenweg

Nicht im Repo enthalten sind die lokalen Marktarchive und M13.44-Minutenpfade. Ohne diese ist nur die Statistik ab den Wochenmatrizen reproduzierbar. Keine fremden Pickles laden. Lokales Arbeitsverzeichnis der M13.44-Rechnung mit src/days0..7.csv, select30.py samt Ausschlüssen, cache, full, meta, series, first.csv und second.csv. Daneben m18oi/oi.csv (id,oi), m18liq/liq.csv (day,notional,buy,sell,complete), m18m15/trades.csv (strategy,day,coin,pnl). CODE auf diesen Quellordner setzen. Für die Referenz zusätzlich das unabhängige scripts/m18_reference aus #2549 im PYTHONPATH.

    python "$CODE/features.py"
    g++ -std=c++17 -O3 "$CODE/account.cpp" -o ./m18_account
    ./m18_account > accounts18.csv
    python "$CODE/study.py"
    python "$CODE/diagnostics.py"
    python "$CODE/reference_check.py" ./m18_account

16 Alt-Kontoläufe mit und ohne doppelte Kosten gegen M13.44 abgeglichen. Die drei Regelentscheidungen wurden auf allen Eingaben gegen Claudes Funktionen geprüft, jeweils mit demselben übergebenen Volumenwert. Die Referenz prüft zusätzlich die 40 Signalkontraste und Holm-Korrektur. Das ist keine unabhängige Prüfung der Rohkurse oder der Kontomaschine.

## Datenabdeckung und Kontrolle

4.646 der 15.127 OI-Paare sind verfügbar (1.476 früh, 3.170 spät). Quelle data.binance.vision/data/futures/um/daily/metrics, sum_open_interest in Kontrakten. 4.642 Paare um 00 UTC, vier beidseitig fünf Minuten früher. Der Abruf erfolgte in nach SHA-256 der Ereignis-ID festgelegter Reihenfolge. Nach Zugriffsfehlern wurden Einzellücken und ein begrenzter Teil der Paare nachgeladen. Fehlende Werte bleiben unbekannt. Kein Anspruch auf Repräsentativität. SHA-256 der OI-Eingabe 097ceb080fb48a36a00cf817e70e523fcc2206e1bad742daa8c7bee7c68822d8. Funding-Merkmal für alle Fälle. Liquidationsdaten aus datasets.tardis.dev/v1/binance-futures/liquidations, Dezember 2021 bis November 2026.

Fünf lokale Tests plus 26 Referenztests. Alle 48 Inferenzresultate aus den Matrizen reproduziert. Kleinster korrigierter p-Wert 0,07488. Kein Nachweis bei 5 Prozent. Die abweichende Volumenreferenz liefert für die Short-Pausenregel +52,45 / +55,66 USDT bei Normalkosten gegenüber +50,29 / +25,73 in der Hauptrechnung, jeweils unter der Basis. Die Varianten wurden getrennt dokumentiert.
