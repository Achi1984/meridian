# M4.1 · Versuchsregister

Der Prüfer liest den [historischen Bestand](historical-trial-ledger-20261015.json) mit dem bisherigen Validator und kontrolliert dessen Dateihash. Die 20 Einträge umfassen 17 abgeschlossene, zwei fehlgeschlagene und einen technisch ungültigen Versuch. Ein abgeschlossener Lauf kann ein negatives Ergebnis haben. Die zwölf Ergebnisdatensätze werden separat gezählt. Der Bestand bleibt lückenhaft. Die Gesamtzahl der Versuche, historische Fensterüberschneidungen und das Restbudget sind unbekannt.

## Anwendung

```sh
node --test test/trial-register.test.js
node scripts/research/trial-register.mjs
node scripts/research/trial-register.mjs vorheriges-register.json
```

Der optionale Vergleich mit einem früheren Stand verwirft Löschungen, Umsortierungen und Änderungen bestehender Einträge. Ohne Vergleich meldet die Ausgabe `prefixChecked: false`. Exitcode 1 kennzeichnet ungültige Einträge, 2 kennzeichnet eine Überschneidung mit einem Holdout. Exitcode 0 bestätigt allein die formale Prüfung. Das Werkzeug liest ausschließlich Metadaten, startet keine Versuche und erteilt keine Freigaben.

## Eintragen

In [trial-register.json](trial-register.json) je dokumentiertem Versuch eine Zeile an `attempts` anhängen, auch bei Fehlschlägen und Abbrüchen. Das Register startet leer. Beispiel mit frei erfundenen Testwerten.

```json
{
  "attemptId": "fixture-1",
  "strategyIdentity": "fixture",
  "family": "example",
  "variant": "A",
  "codeCommit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "stage": "SYNTHETIC",
  "startUTC": "2000-01-01T00:00:00Z",
  "endUTC": "2000-02-01T00:00:00Z",
  "status": "FAIL",
  "runIdentity": {"provider": "fixture", "runId": "demo", "runAttempt": 1},
  "evidence": "test/trial-register.test.js"
}
```

- `PASS` und `FAIL` beziehen sich auf das vorher festgelegte Prüfkriterium. Weitere Zustände sind `TECHNICAL_INVALID`, `CANCELLED` und `ABORTED`. Beleg und Codeversion müssen nachvollziehbar sein. Ihre Authentizität wird hier nicht bestätigt.
- Eine Kombination aus Anbieter, Lauf und Versuch darf nur einmal vorkommen. Für Altläufe mit unbekannter Versuchsnummer bleibt die ganze Laufkennung gesperrt. Gleiche Strategie, Variante, Stufe und Zeitspanne werden als wiederholter Entwurf ausgewiesen.
- Bei `DEVELOPMENT` und `HOLDOUT` zählt der Beginn mit, das Ende ist exklusiv. Sobald mindestens eine Seite ein Holdout ist, meldet der Prüfer je neuem Eintrag die erste zeitliche Überschneidung, auch bei neuer Familie oder einem Abbruch. Das ist ein Prüfhinweis. Unterschiedliche Märkte können dieselben Zeiträume belegen. `SYNTHETIC` bleibt davon getrennt.
- Die unabhängige Freigabe erfordert weiterhin das [rollierende Verfahren](../../research/rolling-2027/README.md). Auch eine leere Trefferliste belegt keine Unabhängigkeit.
