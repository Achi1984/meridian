# Meridian · Stufenplan vom 30.12.2026

Arbeitsstand in #3166 und #3164. Jeder Schritt endet mit einem prüfbaren Ergebnis.
Ein grüner Test belegt die geprüfte Funktion. Eine Strategieentscheidung braucht eigene Evidenz.

| Stufe | Verantwortung und Stand | Abnahme vor dem nächsten Schritt |
|---|---|---|
| 1 · Jahreswechsel absichern | Betrieb, #3163 auf main, #3164 im Prüfstand | V12 prüft PR und Push offline. Ab 31.12.2026 23:45 UTC (15 Minuten Puffer) bleiben alte Forschungsdateien erhalten. Am ersten regulären Lauf nach Umstellung Vorgänger, geänderte Pfade, operations.json und beim nächsten vollständigen Tag beide until-Werte prüfen. Bei blocked Ursache untersuchen, keine Neuinitialisierung. |
| 2 · Versuche erfassen | Forschung und Gegenprüfung, #3030 und #3166, zwei Einträge | Jede Hypothese mit führendem Issue, Regeln, Varianten, Kontrollen, Kosten, Datenstand und Urteil belegen. Fehlversuche und Varianten aus dem Altbestand abgleichen. Nachrechnungen entdoppeln. Bis zur Klärung keine Gesamtzahl und kein daraus berechneter Schwellenwert. |
| 3 · BTC-Ausstiege erklären | Analyse, #3153 und #3157 | Dieselben Einstiege und Mengen paaren. Kursanteil, Gebühren, Funding und verbleibende Differenz getrennt erklären. Summen mit dem Journal abgleichen. Fehlende Ausführungen markieren. Doppelte Kosten und Weglassen jedes einzelnen Paars ausweisen. Keine Optimierung an diesen Beobachtungen. |
| 4 · Native iOS-Ansicht | iOS, #3155 und #3157 vorab auf Abhängigkeiten prüfen | Lesend je Strategie Quelle, Stichtag, Stichprobengröße, Nettoeffekt und Ablehnungsgrund zeigen. Veraltete oder fehlende Daten, große Schrift und VoiceOver im Simulator prüfen. Geräteabnahme und TestFlight getrennt dokumentieren. |
| 5 · Eine Alternative prüfen | Forschung, getrennte Revision nach #3080 | Vor Datenzugriff eine Regel und Vergleichsstrategie mit Kosten, Risiko, Testfenster und Abbruchkriterien festschreiben. Nur freigegebene Auswertung mit dokumentierter Datenfreigabe. Unabhängige Nachrechnung, doppelte Kosten, Weglassen der fünf besten Wochen und Drawdown bei gleichem Kapital. Bei zu wenig Daten bleibt die Entscheidung offen. |
| 6 · Betrieb entscheiden | Betreiber | Erst nach gesonderter Freigabe isoliert im Paperbetrieb vergleichen. Ausfälle und abgewiesene Signale mitzählen. Keine automatische Übernahme, auch nach 30 Tagen. |

## Nach einer Unterbrechung

1. STATUS.md, offene Issues und zugehörige PRs lesen. Auf GitHub den neuesten Commit mit den Prüfläufen vergleichen. Bereits erledigte Schritte überspringen.
2. Im selben Issue den nächsten offenen Abnahmepunkt bearbeiten. Bei abgebrochener Veröffentlichung zuerst den Zielbranch und den Vorgänger kontrollieren. Keine historischen Marktjobs erneut starten.
3. Prüfstand vom Repository-Stamm offline wiederholen.

```sh
python3 -B -m unittest discover -s scripts/v12
PYTHONPATH=scripts/v12 python3 -B -m unittest discover -s scripts/desk_review
python3 -B scripts/desk_review/registry.py
```

Der frühere Bericht unter output/report.json enthält nach dem Wechsel auch den historischen Scannerstand. Der aktuelle Scan steht in output/operations.json auf v12-data. Die alte Anzeige liest weiter den historischen Stand. Das Feld status beschreibt die Kontofortschreibung, nicht die Qualität des Scans. Bei STOP bleibt der Scan getrennt verfügbar. Keine neuen Zeitpläne, Orderwege oder Änderungen an M19.183.
