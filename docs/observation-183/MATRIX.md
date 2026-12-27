# M19.183 · Zentrale Freigabematrix · 27.12.2026

[Ergänzende Offline-Prüfungen und Langfristplanung](EVIDENCE.md)

**GESPERRT.** Entscheidung bis 31.12.2026 um 18 Uhr Wien. Empfehlung an Christoph, keine Betriebsfreigabe. Diese Dokumentenprüfung deckt 10/10 Bereiche ab, davon 0 betrieblich abgenommen. Keine neuen Marktdaten oder Varianten. [Ausgangsstand 2cf10ba](https://github.com/Achi1984/meridian/tree/2cf10bab0fbf2f1f9878c2a7ecf9024de29b55f1/docs/observation-183) · [Regeln](../freeze-183/README.md) · [Prüfaufträge](https://github.com/Achi1984/meridian/issues/3031#issuecomment-8128376128).

## Abnahme vor einer Beobachtung

Zuständigkeiten sind Aufträge, keine Unterschriften. Codex verantwortet die Dokumentation und die synthetischen Vorprüfungen. Claude prüft die zehn Quellen unabhängig, Copilot entwirft die technische Trennung, Codex prüft den getrennten Copilot-Entwurf. Wer baut, nimmt nicht ab. Die aktuellen Teilberichte stammen von Codex-Prüfern. Die externen Antworten stehen aus.

| Bereich | Status | Verantwortlich für Nachweis | Erforderlicher Beleg |
|---|---|---|---|
| M19.183 | Lokal bestanden | Codex | 50 Quellhashes gegen den eingefrorenen Stand geprüft. Vor Übergabe erneut unabhängig verifizieren. |
| [execution](crypto.md) | Hoch, offen | Datenhalter | 96 abgeschlossene positive 15-Minuten-Balken je vollem Tag und Symbol, richtige Einheiten und gültige Kontraktdaten |
| [paths](crypto.md) | Kritisch, offen | Datenhalter | 1.440 Minuten und 96 Viertelstunden je vollem Tag, keine Entscheidung mit später bekanntem Minutenvolumen |
| [funding](crypto.md) | Kritisch, offen | Datenhalter | Für alle sechs Instrumente vollständiger Abrechnungskalender, tatsächliche Raten und Zeiten. Zusätzliche, doppelte oder fehlende Termine sperren den Vergleich. |
| [pressure](crypto.md) | Kritisch, offen | Datenhalter | Gleichzeitige abgeschlossene Spot- und Futuresintervalle, ms und µs korrekt zugeordnet, Mengen plausibel |
| [strength](crypto.md) | Hoch, offen | Adapterentwickler | Zusätzliche Lesezugriffe der fünf Symbole im Inventar erklären und beide Fenster reproduzieren |
| [interest](crypto.md) | Kritisch, offen | Datenhalter | Verfügbare OI-Mengen bei −35 und −5 Minuten samt Erstbeleg, keine Ersetzung fehlender Werte |
| [phase](crypto.md) | Kritisch, offen | Datenhalter | Je 2.688 vollständige Vorlaufintervalle für BTC und ETH mit UTC-Tagesgrenze |
| [conversion](funds.md) | Kritisch, offen | Datenhalter | Letzter abgeschlossener Stundenschluss, maximal eine Stunde alt, Nullhandel separat geklärt |
| [benchmark](funds.md) | Kritisch, offen | Datenhalter | Primärauktion, Kalender, Schlussfortschreibung, Gebühren und Drittelung für alle drei ETFs belegt |
| [actions](funds.md) | Kritisch, offen | Datenhalter und Christoph | Emittentenabgleich, Splits, Anspruch, Gutschrift, Wiederanlagepreis und Restansprüche vorab eindeutig dokumentiert |
| Alle Quellen | Offen | Datenhalter | Identität benennen. Je Quelle Recht zur Aufbewahrung und Zweitprüfung, keine Mehrkosten, Fristen, Revisionen, Lückennachweis sowie Publikations-, Empfangs- und Speicherzeit belegen. |
| Messadapter | Offen | Codex, Prüfung Claude | Separater Kalender ohne zusätzliche Dezembertage, Laufzeitversionen fixiert. Zwei synthetische Endläufe mit identischen Signalen und Buchungen, Endwertdifferenz maximal 0,01 USD. |
| [Rechte](ROLES.md) | Lokal bestanden, Betrieb offen | Copilot und Betreiber | Getrennte Konten auf Zielsystem, Sperre für Entwickler und Auswerter, Monitoring nur vier Statusfelder, Negativtests mit Testobjekten |
| Wiederherstellung | Lokal bestanden, Betrieb offen | Betreiber, Prüfung Copilot | Unveränderbare Objekte, unabhängiger Speicher und extern geschütztes Manifest. Ausfall und Manipulation nachweisen. |
| Externe Gegenprüfung | Offen | Claude und Copilot | Eigene Prüfberichte mit Commit, Tests, Abweichungen und Erledigungsbelegen. Keine Selbstabnahme. |
| Freigabe | Gesperrt | Christoph | Erst nach vollständiger technischer Abnahme separat und datiert für exakten Commit. Kein Start durch Datum. Bei verpasstem Vorlauf kein Nachholen. |

## Aussagekraft und davon getrennte Bestätigungshürden

[Statistikplan](../freeze-183/STATISTIK.md) unverändert. [Eigene Ganzzahlrechnung](power_check.py) über n=50 bis 336, einseitig 0,05/K. Pro n den höchsten Schwellenwert mit mindestens 80 % Teststärke bei angenommenen 65 % bestimmen und daraus das größte zulässige K berechnen. Gegenrechnung mit SciPy binom.isf und binom.ppf ergab dieselben Grenzen.

| Versuche K | Rotationstage n | Siege mindestens | Teststärke bei 55 % / 60 % / 65 % |
|---:|---:|---:|---:|
| 178, nur Untergrenze | 202 | 126 | 2,03 % / 26,95 % / 80,44 % |
| 1.000, Beispiel | 246 | 154 | 0,95 % / 22,18 % / 80,43 % |
| 5.000, Beispiel | 287 | 180 | 0,49 % / 18,98 % / 80,89 % |
| 36.582, rechnerische Obergrenze | 332 | 209 | 0,20 % / 14,87 % / 80,00 % |

Ab 36.583 kein zulässiges n. Die diskrete Schwelle erklärt, weshalb die höchste Grenze bei 332 Tagen liegt. Kein Schätzwert für K. Bereits 202 von 336 wären 60,1 % Belegung. [Historische Ergebniszeilen](../verification-183/scores195.csv) bei 7 bp zeigen 181−34=147 Rotationseinstiege 2022–23 und 249−74=175 auf OKX 2024 bis 30.11.2026. Keine Addition der Kostenfälle. Selbst sämtliche Einstiege einschließlich ALGO pro einzelnem Berichtsjahr lagen unter 202. Das ist ein Plausibilitätsvergleich, keine Prognose.

- **Registerverantwortlicher und unabhängiger Statistiker** müssen K oder eine sichere Obergrenze belegen. Das fehlt. Keine bestätigende Prüfung. 2027 bleibt selbst bei vielen Signalen rein beschreibend.
- **Statistikprüfung** muss bedingte Nullschranke, Abhängigkeit durch Marktphasen, ALGO und fortgeschriebene ETF-Schlüsse sowie Austauschbarkeit der Tagesplätze begründen. Für die Zufallskontrolle bei K=178 wären 35.600 Permutationen nötig. Keine durchgeführt. Rechenbudget offen. Die Teststärke gilt nur für den Einzeltest unter unabhängigen Tagen. Sie misst keinen erwarteten Gewinn.
- **Christoph** entscheidet ausschließlich über eine beschreibende Beobachtung. Bei zu wenigen Tagen unentschieden. Bei Vorabeinsicht, Regeländerung oder irreparabler Lücke ungültig. Keine Verlängerung. 02.01., 15.02. und 16.06. nur technische Kontrollen. Einmalige Auswertung 15.02.2028 um 18 Uhr Wien. Negative Frühperiode bleibt Ausschlussgrund für Kapital. Keine Steuer- oder Echtgeldfreigabe.

## Reproduktion

Im Verzeichnis erst sha256sum -c SHA256SUMS, dann python3 -B -m unittest -q, python3 -B roles.py und python3 -B power_check.py ausführen. [Vorprüfungen](preflight.py) prüfen nur künstliche Belege für einen Tag und je ein Instrument. Die Prüfungen verifizieren keine Anbieteridentität und sind an keinen Bot angeschlossen. Aktueller Umfang 47 Tests, zusätzlich separate Rollenprobe. Betrieb bleibt gesperrt.
