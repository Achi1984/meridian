# M19.183 · Private historische Prüfung · 27.12.2026

**Nur Offline-Prüfung. Keine Freigabe.** [Eingefrorene Regeln](https://github.com/Achi1984/meridian/tree/a07fb4abec15c0c6b8dc65c0b5acb5946e987957/docs/freeze-183). Der Entwicklungsstand endet am 30.11.2026 UTC. Kein Datumsschalter, keine Akquise, kein laufender Bot, kein Zugriff auf Beobachtungen aus 2027.

## Vorgehen

1. adapter.py akzeptiert nur das private Archiv v2 mit SHA-256 0560c4c65e16016241fc2c87d78aea6ac1e5cbe657e108669fd4b2b17a975586. Die Prüfung umfasst das fixierte Manifest, alle 577 Dateien, Zeitachsen und vorhandene Prüfsummendateien. Nur im privaten temporären Verzeichnis entpacken. Keine Einzelereignisse oder Marktdaten hochladen.
2. rotation.py ermittelt den Rotationsstrom aus Tages- und Viertelstundenkursen, Funding und der vorangehenden 28-Tage-Phase. algo.py bestimmt aus Kursen, Volumen, Spot- und Perpetual-Kaufanteilen die ALGO-Signale ohne vorgegebene Signalliste. Erst anschließend werden die jeweiligen Minutenpfade, Open Interest und Bestätigungsdaten gelesen. Zwei archivierte ALGO-Pfade im Vorlauf zählen nicht als Signale. Früh und spät sind getrennte Zeitfenster.
3. Der Adapter übersetzt die Eingaben in das Format des **unveränderten** study180.ledger. Nur die 50 gebundenen Dateien aus scripts/m19100 am Commit 76be224287752ed6dc916646055039dbab9f281a werden in eine leere Umgebung kopiert. Modus algo_long mit der Route 183 und limited=False entspricht study195.py. Die bisherige historische Uhrsperre bleibt wirksam. Der vollständige studienübergreifende Lader mit seinem Dezember-Raster und fremden Kontrollstrategien wird nicht aufgerufen. Keine künstliche Verlängerung von Reihen.
4. reference.py liest die bisherige unabhängige Gegenrechnung m19183.py mit festem Hash. Ein Beobachter erfasst im Speicher den tatsächlichen Pfad ohne die Zufallsvergleiche. Er verändert keine Datei und ruft keine Strategievariante auf. reconcile.py gleicht alle geplanten Einstiegszeiten und Symbole, jede realisierte Buchung einschließlich Teilausstiegen, Stückzahl, Ein- und Ausstiegskurs, Gebühren, Funding und Netto ab. Zeiten und Symbole müssen übereinstimmen, absolute Zahlentoleranz je Feld 1e-8. Gegen scores195.csv höchstens eine halbe Einheit der sechsten Nachkommastelle.
5. Die beiden GitHub-Agenten liefern zusätzliche isolierte Prüfer. Die Ausführung an privaten Eingaben erfolgt lokal durch den Lead. Beide Agenten erhalten ausschließlich Spezifikationen und synthetische Beispiele. Der Rohdatenbestand bleibt privat.

## Grenzen

Der Test prüft die Rechenwege auf dem archivierten Bestand. Er kann weder damalige Meldeverzögerungen noch spätere Datenrevisionen ausschließen. Zeitstempel im Archiv sind kein unabhängiger Nachweis der Veröffentlichung. Die vorhandenen Ausführungspfade, Eröffnungskurs-Proxys, Kostenannahmen und die Ausführbarkeit am Markt bleiben Modellannahmen. Keine unabhängige Zweitquelle für die Marktdaten, keine Freigabe von Lizenzrechten. Keine Aussage über die Vollständigkeit des Versuchsregisters oder einen künftigen Handelsvorteil. 2027 bleibt bis zu einer gesonderten Freigabe gesperrt.

## Wiederholung

Python 3.12.16 mit NumPy 2.3.5, pandas 2.2.3 und PyArrow 25.0.1. Die Variable CODE verweist auf scripts/m19100 am oben angegebenen Originalcommit. ZIP ist die lokale Datei Meridian_Archiv_2026-11-30_v2.zip. Aus diesem Ordner ohne Zugangsdaten arbeiten. Nur der folgende Gesamtaufruf prüft beide externen Module. Die Uhrsperre des Originals kann spätere Läufe verhindern. Die Uhr nicht verstellen.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -q test_private
python3 -B run_private.py "$ZIP" "$CODE"
```

Der Compiler für die ursprüngliche Gegenrechnung in reference.py akzeptiert ausschließlich die festgelegte Datei m19183.py. Diese ist eine Kopie des alten Audits, kein zusätzlicher Einstiegspunkt für die Prüfung. Keine fremden Eingabedateien oder Module ersetzen.

## Agenten und Prüfgrenzen

[Claude-Bauauftrag](https://github.com/Achi1984/meridian/actions/runs/52150940165) mit Prüfcode aus dem Artefakt ergebnis, als claude_raw.py übernommen. Zeilenprüfung der fünf jüngeren OHLCV- und Fundingreihen plus Hash aller 577 Extrakte. Der Adapter verlangt zusätzlich das vollständige Fundingraster pro Markt. Der gültige Bestand enthält 511.200 Kerzen und 15.975 Fundingzeitpunkte in diesem Teilumfang.

[Copilot #3033](https://github.com/Achi1984/meridian/pull/3033) kontrolliert die Buchungssätze. Die Erstfassung 1dcad2de reservierte zu früh die Ausstiegsgebühr. Synthetischer Gegenbeleg mit Einstiegskurs und Ausstiegskurs 1, Menge 500/1,0007, 7 bp. Die Originalregel reserviert beim Eintritt genau 500, Kosten für beide Seiten fließen erst in die Nettoabrechnung ein. Der Regressionstest umfasst die exakte Grenze und eine Überschreitung für beide Kostenfälle. Keine Änderung der Handelsregel.

Bei einer Abweichung keine automatische Korrektur von Kursen, Parametern, Dateien oder Positionsgrößen. Ergebnis bleibt gesperrt. Eine vollständige externe Abnahme ab unabhängig erhobenen Daten ist von diesem Offline-Abgleich getrennt.

## Belegstand und Tests

- Claude, [Artefakt aus Lauf 52150940165](https://github.com/Achi1984/meridian/actions/runs/52150940165), Datei docs/claude-183-raw/check.py. Die SHA-256 der unveränderten Kopie ist in run_private.py verankert. 22 synthetische Tests des Agenten lokal bestanden.
- Copilot, [korrigierter Quellstand 6ecd6b0c](https://github.com/Achi1984/meridian/blob/6ecd6b0c057bbfd9f7313a0bb8aab90089de834c/docs/copilot-review-183/ledger.py). 11 Tests des separaten Ledger-Moduls lokal bestanden.
- 13 zusätzliche Tests in test_private.py prüfen unter anderem Archiv- und Codebindung, Zeitgrenzen, ungültige Zahlen, geänderte Buchungen und beide Gebührenstufen. Sämtliche Tests verwenden synthetische Werte oder vorhandene Hashes. Testdaten mit unzulässigen Zeitmarken sind keine Marktbeobachtungen.

## Ergebnis der privaten Gegenrechnung

[Maschinenlesbarer Prüfbericht](result.json). Die vier Fälle stimmen mit den publizierten Werten gerundet auf sechs Nachkommastellen überein. Je Kostenstufe 438 Signale, 430 Einstiege, 436 Ausstiegsbuchungen einschließlich sechs Teilverkäufen. Acht Einstiege entfielen wegen einer bestehenden ALGO-Position. Keine Doppelzählung der identischen Signale aus den Kostenfällen. Keine Abweichung bei Zeitstempeln, Symbolen oder Ein- und Ausstiegskursen. Größte absolute Differenz je Nettobuchung unter 0,000000000001 USDT.

| UTC-Fenster | Signale | Einstiege | Ausstiegsbuchungen | Netto 7 bp | Netto 14 bp |
|---|---:|---:|---:|---:|---:|
| 2022–2023 | 185 | 181 | 181 | −166,601608 | −267,791341 |
| 2024–30.11.2026 | 253 | 249 | 255 | +1.420,496677 | +1.244,430046 |

Netto in USDT bei 1.000 USDT Startkapital. Börsenwechsel der Rotation zwischen den Zeiträumen. Rein historische Prüfung. Kein Nachweis eines belastbaren Vorteils.
