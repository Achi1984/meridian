# ME1 · Technische Gegenprüfung zu PR #3225

Stand 30.12.2026. **Nach Korrektur der technischen Befunde gibt es in der lokalen Prüfung keinen offenen Blocker.** Die Gegenprüfung umfasst die vorab festgelegten Formeln, den Sitzungskalender, die dauerhafte Buchung und den Workflow. Es wurden ausschließlich synthetische Kurse verwendet. Historische Renditeangaben, die Datenverfügbarkeit auf GitHub Actions und der erste Lauf auf `main` sind damit nicht nachgewiesen.

## Unabhängige Nachrechnung

| Prüfpunkt | Ergebnis |
|---|---|
| Kalender | Die Wochentagsregeln, Karfreitage, die Einführung von Juneteenth 2022 und sechs außerordentliche Schließtage ergeben 5.895 Sitzungen vom 30.07.2002 bis 31.12.2025. Für 2026–2029 ergeben sich 1.004 Sitzungen. Alle Übergänge und alle Monatsrestzahlen stimmen. |
| `target()` | Alle 753 Sitzungen 2027–2029 stimmen mit einer separaten Berechnung aus Monatslisten, einem periodischen Richtungswechsel und Schwellenwerten von −2,5 bis +2,5 % überein. Das Ziel am 22.01.2027 hält TLT vom 25. bis 29.01. Beim Monatswechsel greift der Rückblick vom Signalschluss aus. |
| `book()` | Bei einem Wechsel von 0 auf +0,75, dann −0,25 und einer fehlenden Entscheidung fallen für beide Beine zusammen 1,5, 2 und 0,5 Basispunkte Umsatzkosten an. Der synthetische Spread beträgt über Nacht +1,5 %, tagsüber −1,0 % und zwischen den Schlusskursen +0,52 %. Nach Kosten ergeben sich für die Rebalancing-Komponente A +37,5, −15 und −0,5 Basispunkte, für B −76,5, +135,5 und −38. |
| Voller Papierzeitraum | Bei konstanten Preisen von 100 ab 02.01.2026 und einem Lauf je Sitzung vom 04.01.2027 bis 31.01.2029 entstehen 19 technische und 503 gewertete Buchungstage, 120 gewertete TLT-Tage, keine verpassten Ziele, Revisionen oder Abbrüche. |
| Kostenkontrolle | 24 Ein- und 24 Ausstiege kosten jeweils 2 Basispunkte. Der Zins gilt an 120 Tagen. Die Kontrollformel `(1−0,04/252)^72 × (1−0,04/252−0,0002)^48 − 1` ergibt −2,824505 %. Beide Bücher zeigen −2,825 %. Das ist ein Kostentest ohne Kursbewegung. |

## Behobene Befunde

- Die Anzeige rundete −14,9996 % auf −15,000 % und konnte den Stopp vorzeitig auslösen. Jetzt entscheidet die erste tatsächliche Schwellenberührung im gespeicherten Tagesverlauf von Buch A. Der Test trennt −14,9996 %, −15 % und −15,0001 %. Ein ausgelöster Stopp bleibt bestehen.
- Unterschiedlich lange Kursreihen, doppelte Daten, falsche Symbole, ungültige Preise und eine trotz gleicher Länge ausgetauschte Sitzung führen zu einem Fehler. Die gespeicherten Buchungen überstehen Kursrevisionen. Fehlende alte Buchungen und verspätet datierte Entscheidungen können keinen neuen Verlauf erzeugen. Die Uhrzeit wird nach dem Kursabruf erneut gelesen.
- Der PR führt nur synthetische Tests mit Leserechten aus. Die Veröffentlichung auf `main` nutzt die gelesene Dateiversion für alle Schreibversuche. Ein lokaler Test der Shell-Schritte mit simuliertem `gh` prüfte fünf Fälle. Erstanlage und Aktualisierung gelangen. Ein gelöschter Bestand, HTTP 403 und ein konkurrierender Schreibzugriff führten zum Abbruch. Alle Shell-Schritte bestanden `bash -n`.
- Die zusätzliche Freigabedatei, ihre Funktion und der Sperrtest entfallen gemäß Entscheidung von Christoph. Handelsregeln, Kosten, Termine und die 15-%-Grenze bleiben unverändert. ME1 schreibt ausschließlich sein eigenes Paper-Protokoll.

## Nachweis

Unter Python 3.12.16 bestanden alle 20 Tests. Die Ausgangsfassung bestand 15 Tests. Ein Freigabetest entfällt und sechs Gegenprüfungen kommen hinzu.

```sh
cd scripts/backtest
python3 -m unittest -v test_month_end_flow
```

Den ersten erfolgreichen Workflow auf `main` und die veröffentlichte Datei `meridian-forward-month-end.json` auf `paper-dashboard-data` separat im PR belegen. Vor dem 04.01.2027 ist ein leeres Entscheidungsprotokoll mit `orders = 0` korrekt.
