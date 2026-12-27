# M19.183 · Technische Nachweise und langfristige Messbarkeit

27.12.2026 · **Keine Betriebsfreigabe.** [Freigabematrix](MATRIX.md) und [fester Statistikplan](../freeze-183/STATISTIK.md) bleiben maßgeblich. Alle zehn Quellen benötigen weiterhin einen betrieblichen Beleg. Die lokalen Tests prüfen abgegrenzte Fehlerfälle.

## Was zusätzlich geprüft wurde

| Prüfung | Beobachtung | Grenze |
|---|---|---|
| [Privates Archiv v2](../verification-183/README.md) | 13 Tests und vollständige Offline-Wiederholung per run_private.py. 577 Dateien, 511.200 Kerzen und 15.975 Funding-Einträge des Claude-Prüfers. Copilots Buchungsprüfung für beide Zeiträume und beide Kostensätze. Gesamtergebnis inhaltlich identisch mit result.json. | Vorhandene hashgebundene Programme durch Codex ausgeführt. Keine neue Begutachtung durch Claude oder Copilot. |
| [Funding](archive_grid.py) | Separat alle sechs Instrumente inklusive ALGO geprüft. 01.01.2024 bis 30.11.2026 UTC, je 3.195 Zeitpunkte. 19.170 insgesamt, keine fehlenden oder zusätzlichen Zeitpunkte gegenüber dem Achtstundenraster. Die 15.975 sind enthalten. | Eine vor dem Speichern entfernte Meldung bleibt unsichtbar. Der Abgleich mit einem unabhängigen Börsenkalender fehlt. |
| [Sieben Kryptobereiche](crypto_probe.py) | 2.802 künstliche Erstmeldungen. Lücken, Einheitenfehler, doppelte und zusätzliche Termine, unbekannte Veröffentlichung und Überschreitung der Testfrist werden abgewiesen. Tagesgrenze mit preflight.py abgestimmt. | Metadaten eines Testtages. Fünf Sekunden sind eine künstliche Testfrist. Kein Nachweis für pünktliche Produktion oder 28 Tage Vorlauf. |
| [ETF-Belege](etf_probe.py) | Sechs Auktionen, Ausschüttung, Split, vorgegebene Wiederanlage einschließlich Gebühr und Restbetrag. 17 Gegenbeispiele abgewiesen. | Ohne echte Primärbelege. Der Probezeitpunkt ist keine Festlegung für kleine Ausschüttungen oder offene Ansprüche. |
| [Zugriff und Wiederherstellung](ROLES.md) | Sieben Rollen, acht isolierte Prozesse. Netzwerk getrennt. Wiederherstellung zwischen zwei Dateisystemen. Manipulierte Sicherung trotz passender lokaler Quittung abgelehnt. | Derselbe Host und dasselbe Hostkonto. Kein Nachweis für dauerhaften, separat administrierten Speicher. |

47 lokale Tests im Beobachtungspaket, zusätzlich die Rollenprobe, 13 historische Modultests und der Hashabgleich aller 50 eingefrorenen Quelldateien. Die zwei Prüfpakete haben unterschiedliche Aufgaben. Kein Agent erhielt private Daten über GitHub.

## Wie lange müsste ein eigenständiger Bestätigungstest dauern?

**Kein Vorschlag zur Verlängerung von 2027.** Die folgende Sensitivitätsrechnung benutzt ausschließlich Annahmen. Für ein späteres, eigenständig vorab registriertes Vorhaben wären vollständig unberührte Daten erforderlich. Die hypothetischen 55 und 60 Prozent ersetzen die eingefrorene Planannahme von 65 Prozent nicht.

| K | Angenommene Siegquote | Mindesttage | Mindestsiege | Jahre bei 60 / 75 / 100 Rotationstagen pro Jahr |
|---:|---:|---:|---:|---:|
| 178 | 65 % | 202 | 126 | 3,37 / 2,69 / 2,02 |
| 178 | 60 % | 459 | 267 | 7,65 / 6,12 / 4,59 |
| 178 | 55 % | 1.841 | 995 | 30,68 / 24,55 / 18,41 |
| 1.000 | 65 % | 246 | 154 | 4,10 / 3,28 / 2,46 |
| 1.000 | 60 % | 559 | 326 | 9,32 / 7,45 / 5,59 |
| 1.000 | 55 % | 2.237 | 1.211 | 37,28 / 29,83 / 22,37 |
| 5.000 | 65 % | 287 | 180 | 4,78 / 3,83 / 2,87 |
| 5.000 | 60 % | 652 | 381 | 10,87 / 8,69 / 6,52 |
| 5.000 | 55 % | 2.609 | 1.414 | 43,48 / 34,79 / 26,09 |

Die drei Jahresraten sind Rechenszenarien. Die historischen 147 und 175 Rotationseinstiege aus zwei verschieden langen Fenstern sind keine garantierten Jahresraten. Die Dauer ist n geteilt durch angenommene Jahresrate ohne Ausfälle. K=178 ist eine Untergrenze. Ein Sieg bedeutet, dass das Gesamtkonto im Tagesintervall besser als der ETF-Vergleich abschneidet. Ein Sieg kann ein kleinerer Verlust sein.

[Exakte Rekursion](horizon.py) ab n=50 bis 6.000. Einseitiger Binomialrand unter 50 % höchstens 0,05/K und mindestens 80 % Teststärke unter der jeweiligen Alternative. Bei jedem zusätzlichen Tag wächst der obere Rand um die Wahrscheinlichkeit, genau einen Erfolg unter der Schwelle zu liegen und dann zu gewinnen. Falls erforderlich wird die ganzzahlige Grenze um eins angehoben. [Numerischer Gegencheck](verify_horizon.py) mit [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binom.html) über alle n bestätigte neun Schwellenpaare und beide Wahrscheinlichkeiten mit absoluter Toleranz 1e-12. Beide Rechnungen stammen von Codex.

**Entscheidungsgrenzen.** Die 80 % beziehen sich allein auf die Gewinnhäufigkeit bei unabhängigen Tagen. Schon bei 60 % und K=178 übersteigt die Mindestzahl die 336 verfügbaren Zeitfenster. Ohne belastbare Obergrenze für K, begründete bedingte Nullschranke und Austauschbarkeit der Tagespositionen ist keine Bestätigung möglich. Gemeinsame Marktphasen, ALGO und über Schließtage fortgeschriebene ETF-Kurse können Abhängigkeit erzeugen. Das Ausmaß ist unbekannt. Die gemeinsame Teststärke aller Bedingungen lässt sich aus dieser Rechnung nicht ableiten.

**Empfehlung.** Keine mehrjährige Verpflichtung auf Basis der Siegquote. Vor jeder neuen unabhängigen Studie zuerst Mindestmehrertrag in USD nach Kosten und ein akzeptables Risikobudget festlegen. Dann ein Analyseverfahren für abhängige Renditen, eine feste Endauswertung, Mindeststichprobe und Budget vor Sichtung künftiger Ergebnisse registrieren. Die bestehende frühe Verlustperiode bleibt ein Ausschlussgrund für Kapital. 2027 bleibt gesperrt. Weder Verlängerung noch Übernahme in eine spätere Entwicklungsstichprobe.

## Reproduktion

Im Prüfverzeichnis python3 -B -m unittest -q, python3 -B roles.py und python3 -B horizon.py ausführen. Für den optionalen zweiten Rechenweg python3 -B verify_horizon.py mit vorhandenem NumPy und SciPy. Für den privaten Rastertest python3 -B archive_grid.py "$ZIP" nur mit unverändertem v2-Archiv. Das Verfahren für die historische Wiederholung steht im [Prüfbericht](../verification-183/README.md). Nur aggregierte Nachweise ins Repository übernehmen.
