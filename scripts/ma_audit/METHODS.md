# MA01, MA02, MA04, MA06–08 · Stand #2525

Aufträge #2526 und #2527. Rein lokale Auswertung unter Python 3.11+, NumPy 2.3.5,
pandas 2.2.3. In scripts/ma_audit ausführen. Kein Zugriff auf Händlerkonten
oder Netzwerk. Private Eingaben und Ausgaben außerhalb des Repositories halten.

    python -m unittest -v
    python register.py > /tmp/meridian-index.csv 2> /tmp/coverage.json
    diff -u coverage.json /tmp/coverage.json

## Register und Statistik

sources.sha256 fixiert 61 publizierte Tabellen aus scripts/ am Basiscommit in
coverage.json. Je eine Zeile pro Quellrecord (1-basiert ohne Kopf), Spalten und
Werte bleiben als JSON erhalten. Exakte Gleichheit aller Felder unabhängig von
der Spaltenreihenfolge bleibt als Verweis erhalten. M15.35 Zeilen 1 und 6
entsprechen M15.30 Zeilen 1 und 13. Das Verfahren erkennt keine semantisch
gleichen Regeln mit abweichenden Metadaten. Enthalten sind results, summary,
trials, registry und repeats sowie neun ergänzende Tabellen gemäß Manifest.
Es fehlen unter anderem unveröffentlichte Versuche. Kostenvarianten, Teilzeiträume,
frühere Register und Zusammenfassungen überlappen. Keinesfalls Summen oder
Versuchszahlen aus dem Index bilden. Die Einheiten bleiben quellenspezifisch.

MA08 rechnet Holm für die vorab gebildete M13-Familie anhand der veröffentlichten
85 p-Werte nach und prüft Verweise der 27 Wiederholungen. Kein neuer Bootstrap.
Nur 7-flat-short erfüllt beide Schwellen, kein Konto. Die Vorauswahl ist
explorativ und gilt ausschließlich für diesen Ausschnitt.

MA07 stellt dsr() als Rechenkern nach Bailey und López de Prado (2014),
https://doi.org/10.2139/ssrn.2460551 bereit. Erfordert gleich getaktete
Überschussrenditen, extern begründete effektive Versuchszahl und die Streuung
der nicht annualisierten Sharpe-Werte aller betrachteten Versuche. Nullhypothese
Sharpe null, Stichprobenstandardabweichung, standardisierte Populationsmomente,
keine Autokorrelationskorrektur. Kein Einsatz auf überlappenden Trades.
Weder diese Eingaben noch ein einheitlicher Satz von p-Werten liegen global vor.
Die beiden globalen Felder bleiben daher null (unbekannt).

## MA01 · Reproduktion mit Originalarchiv

    python replay_raw.py /privat/raw1594.jsonl.gz

Prüft SHA-256 des entpackten Archivs vor Auswertung. Reproduziert beide Basen,
doppelte Kosten je Regel, 50 bp je Stopp und Umsatzfilter mit der eingefrorenen
Original-Engine. Abgleich gegen Signale, Basisjournale und sechs Zusammenfassungen
einschließlich DD vor Funding. Kein unabhängiger zweiter Simulator. Das Archiv
lag bei Entwicklung nicht vor. Synthetische Tests ersetzen keinen Nachweis.

## MA02 und MA04 · private Diagnose

    python diagnostics.py /privat/model.csv /privat/paper.csv
    python diagnostics.py /privat/report.json

Eingaben nach m13/validation/paper.py (geschlossene, konsolidierte Ausführungen)
bzw. m13/registry/paper.py. Nur die vollständige gemeinsame Identität erlaubt
Differenzen. Fehlende Schlüssel getrennt je Richtung, keine Ursachenzuschreibung.
Konten separat, Plausibilität von Start + gemeldetem Gesamtnetto gegen Equity
mit absoluter Toleranz 0,00001 USDT. Alter bezogen auf Berichtsstichtag.
Kein Nachweis vollständiger Handelsjournale oder korrekt berechneter Gebühren.
