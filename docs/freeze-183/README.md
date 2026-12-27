# M19.183 · Eingefroren am 27.12.2026 · Beobachtung gesperrt

Einzige Referenz ist [76be2242](https://github.com/Achi1984/meridian/tree/76be224287752ed6dc916646055039dbab9f281a/scripts/m19100). Der Dokumentationscommit baut direkt darauf auf. Modus 183, limited=False gemäß study195.py. Die Regeln, Kosten, Größen und Zeitpunkte bleiben unverändert. [Bindung und Sperrstatus](freeze.json) · [Prüfsummen](source_files.sha256) · [Gegenrechnung](https://github.com/Achi1984/meridian/tree/debebe0e36ef95f769eab106a7727665df16800b/docs/decision-183).

## Unabhängige Beobachtung 2027

Nur vorbereitet. Ohne ausdrückliche separate Freigabe durch Christoph keine Erfassung, Signalbildung, Auswertung oder Order. Kein Zeitplan, keine Verbindung zu Bots. Die Sperrdatei dokumentiert diese Entscheidung. Sie verändert keine Berechtigungen außerhalb des Pakets. Eine spätere Freigabe benötigt ein separates datiertes Dokument mit Verweis auf genau diesen Stand. Keine rückwirkende Freigabe und kein Nachholen fehlender Tage.

- Vor einem Start die Kalenderanbindung separat prüfen. Original nicht umschreiben und die Zeitsperre nicht umgehen. Datenquellen, Zeitstempel der Verfügbarkeit, Gebühren, Funding, USDT/USD, Ausschüttungen und Laufzeitversionen unabhängig abnehmen. Das historische Gesamtprogramm erwartet unter anderem 20 zusätzliche Dezembertage und ist kein zulässiger Messadapter.
- Bei rechtzeitiger Freigabe 1.–28. Januar nur Vorlauf, ab 29. Januar bis Jahresende UTC ausschließlich vollständige Geschäfte offline simulieren. 1.000 USDT, höchstens je 50 % ALGO und Rotation, 7 und 14 bp je Seite plus Funding. Passiv gleiches Startvermögen, je ein Drittel SPY, QQQ und GLD ohne Umschichtung. Detailregeln im [ursprünglichen Plan](historical-plan.txt).
- Datenhalter und Auswerter trennen. Tagespakete privat und unveränderlich mit SHA-256, Herkunft, Verfügbarkeitszeit und Versionsnummer archivieren. Am 02.01., 15.02. und 16.06. ausschließlich Integrität, Empfang und Zeitraster kontrollieren. Keine Kurse, Signale, Treffer, Positionen oder Kontowerte an Entwickler ausgeben. Keine Anpassung oder Ersatzstrategie. Vorabeinsicht, Regeländerung oder irreparable Lücke machen die Beobachtung ungültig.
- Einzige Auswertung am 15.02.2028 um 18 Uhr Wien. Zwei unabhängige Implementierungen ab denselben Rohdaten. Signal- und Orderlisten müssen übereinstimmen, Endwerte dürfen höchstens 0,01 USD abweichen. Unterschiede einzeln dokumentieren. Ergebnisse ausschließlich deskriptiv. Keine Nutzung zur Entwicklung. Keine Freigabe für Echtgeld.
- Die [statistischen Hürden](STATISTIK.md) bleiben dokumentiert. K und n sind offen. Eine Beobachtung kann nicht nachträglich zum Bestätigungstest erklärt werden. 178 Definitionen sind eine Untergrenze. Schon dann wären 202 Rotationstage nötig. Frühere negative Ergebnisse bleiben bestehen.

## Nachweis

Im Verzeichnis mit Python 3 ohne Zusatzpakete prüfen. Der Prüfer liest ausschließlich Quelltexte und Metadaten. Er hat keinen Startpfad. Die 50 Prüfsummen decken die statisch ermittelte Python-Auswahl ab. Für alle übrigen Dateien gilt der vollständige Quellcommit.

```sh
sha256sum -c SHA256SUMS
python3 verify.py ../../scripts/m19100
python3 -m unittest -q test_freeze
```

[Claude-Anfrage](https://github.com/Achi1984/meridian/issues/942#issuecomment-8126945188) · [Copilot-Prüfung](https://github.com/Achi1984/meridian/pull/3033). Beide können die private Rohdatenabnahme allein auf GitHub nicht erbringen.
