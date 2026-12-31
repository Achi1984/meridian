# QF21–30 · Was bringen komplexere Modelle?

[Vorabregeln #3283](https://github.com/Achi1984/meridian/issues/3283#issuecomment-8247355577) · Historische Diagnose auf bekannten Entwicklungsdaten. Keine Auswahl, Nachkalibrierung, Orders oder Freigabe.

## QF21 · Daten

[TS41](https://github.com/Achi1984/meridian/tree/0530aeaad859ae3c219e273d9541d68688958142/research/ts151/ts41) · 470 UTC-Tageseröffnungen je USDT-Perpetual, 26.09.2023–07.01.2025. Preisrenditen ohne Funding. 60 Renditen zur Initialisierung, danach 409 fortlaufende Auswertungen nach Enddatum (36/366/7). Nur 2024 ist vollständig. Keine unabhängige Stichprobe. Prüfsummen in extract.py und historical.py. Extraktion optional mit python extract.py PFAD_ZU_prices.csv.gz.

Aus research/qf21 mit Python 3.11+, NumPy 2.3.5 und SciPy 1.17.0, aufbauend auf ../qf aus #3269:

    python -B -m unittest
    python -B historical.py > /tmp/qf21.json
    cmp results.json /tmp/qf21.json

## QF22–26 · Alle Tage nach Initialisierung

| Markt | HMM | Mischung | RMS20 | GARCH MSE relativ zu EWMA | Tages-RMS GARCH / EWMA | Kalman MSE relativ zu Beta60 |
|---|---:|---:|---:|---:|---:|---:|
| BTC | −2,181 | −2,203 | −1,893 | −1,74 % | 1,08 / 1,05 % | entfällt |
| ETH | −1,953 | −1,917 | −1,839 | −1,69 % | 1,13 / 1,08 % | −0,18 % |
| ALGO | −1,001 | −0,759 | −1,047 | −0,76 % | 1,10 / 1,08 % | −0,74 % |
| WLD | 1,022 | 1,353 | 0,974 | −1,57 % | 1,19 / 1,15 % | −0,40 % |

Negative Log-Dichte je Prognose, kleiner ist besser. Volatilität statt Kursrichtung. HMM mit festen 1/3 % Standardabweichung und 95 % Verbleib. Statische Mischung 50:50, RMS20 wählt ab 2 % die höhere Stufe. Bei BTC schlägt die Mischung das HMM im Punktwert. Bei ALGO und WLD schlägt RMS20 das HMM. Keine universelle Verbesserung.

GARCH hat geringere quadratische Varianzfehler, EWMA liegt beim realisierten Tages-RMS überall näher an 1 %. Gewicht bis 1x, keine Renditerechnung. Kalman und rollierendes Beta schätzen mit BTC desselben Tages den Faktoranteil. Die Koeffizienten stehen zuvor fest. Alle drei Intervalle der Fehlerdifferenzen enthalten null. Keine Richtungsprognose.

## QF27–28 · Durchschnittliche Basispunkte nach 22 bp Kosten

| Markt | BTC voraus 1 / 2 Tage | Markt voraus 1 / 2 Tage |
|---|---:|---:|
| ETH | −29,65 / −7,55 | −30,21 / −8,71 |
| ALGO | −48,88 / −13,61 | −4,52 / −0,34 |
| WLD | −25,92 / −9,16 | −32,80 / −8,17 |

Vorzeichen der früheren Rendite mal Zielrendite. Bei Null keine Kosten. Lag 1 unterstellt sofortige Beobachtung zum Eröffnungspreis, Lag 2 einen Tag Verzögerung. 6 bp Gebühren und 5 bp Slippage je Seite wie TS41. Alle zwölf Richtungswerte auch bei 44 bp negativ. Korrelation, Bruttowerte und Teiljahre in results.json. Keine Belege für ausführbare Quotes, Volumen, tatsächliche Latenz, Funding oder Netto-PnL.

## QF29 · Zwei gleichzeitig gehaltene TS41-Modelle

Residual und Rohmomentum korrelieren wöchentlich mit 0,577. Wöchentlich 50:50, keine zusätzliche Gebühr für das Zurücksetzen. Kosten wie ../qf, je 10.000 gemeinsame Pfade mit mittlerer Blocklänge vier Wochen und 52 Wochen Horizont.

| Fall | Ende aus 1.000 USD | Max. Rückgang auf Wochenbasis | Simulierter Verlustanteil |
|---|---:|---:|---:|
| Netto | 1.466,74 | 56,78 % | 28,43 % |
| Kostenstress | 1.173,90 | 60,85 % | 40,53 % |
| Ohne fünf beste Mischwochen | 637,31 | 62,08 % | 84,93 % |

Gegenüber Residual allein sinkt das Endkapital und steigt der maximale Rückgang. Keine unterwöchige Marginprüfung. Claude #3285 bestätigt Endstände und historische Rückgänge auf identischer Datei (Lauf 52921929008, Artefakt 18311898222). Die Simulation gehört nicht zu dieser Gegenrechnung.

## QF30 · Unsicherheit

paired95 enthält punktweise 95%-Perzentilintervalle der gepaarten mittleren Fehlerdifferenz (erstes minus zweites Modell). Stationärer zirkulärer Bootstrap, mittlere Länge sieben Tage, Seed 3261, 10.000 Pfade. Nur ETH schließt bei GARCH gegen EWMA null aus. Keine Korrektur für Mehrfachvergleiche, kein Nachweis eines Handelsvorteils. Keine Kombination aktivieren. Der erste lokale Testlauf traf einen falschen Schlüssel im Test der Gewichte. Testzugriff korrigiert, Modell und Ergebnisse unverändert.
