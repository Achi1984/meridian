# Meridian 13 · Stabilisierung

Stand 23.12.2026. Nur Demo und Paper. Keine neuen Strategien oder Konten. 2027 bleibt reserviert.

| Auftrag | Ergebnis | Grenze |
|---|---|---|
| M13.01 | Goldregel aus #2250 gespeichert und zurückgelesen. [Referenz](https://github.com/Achi1984/meridian/pull/2344) und unabhängiger Test mit exakten Brüchen. | Keine Testorder. Keine technische Brokersperre nachgewiesen. |
| M13.02 | [Exportkorrektur](https://github.com/Achi1984/meridian/pull/2343) getrennt vom Handelsjournal. [Isolierter Lauf](https://github.com/Achi1984/meridian/actions/runs/51435521872) mit 629 Kerzen und 36 Fundingabrechnungen erfolgreich. | GitHub-Archiv und einzelne Cubrik-Anweisung sind unterschiedliche Formate für den Transport. Kein WLD-Agent gestartet. |
| M13.03 | [Diagnose](scanner/README.md) und Prüfliste. 954 von 1.000 Kursen frisch. 89 Kandidaten zur erneuten Zuordnung. | Keine automatischen Ersatzticker. 46 veraltete Kurse bleiben gesperrt. |
| M13.04 | [Lesender Export](inventory/README.md) für #2319. Getrennte Konten und Zeitstände. | Privates Inventar außerhalb des Repositories. Externe Konten getrennt bewerten. |
| M13.05 | [Integrationsregister](PR_REGISTER.md) des Ausgangsbestands. | Klassifikation nach PR-Dokumentation. Keine Sammelfreigabe. |

## Kontrollen

Gold bei synthetischen 100.000 USD, Preis 3.644,98, 100 Einheiten je Lot und Schritt 0,01 ergibt 0,10 Lots. 0,11 Lots hätten 40.094,78 USD Nominal erreicht. 1.296 Kombinationen aus Kontoständen, Kursen, Kontraktgrößen, Mindestlots und Schritten stimmten mit #2344 überein. Bei der nächsten regulären Ausführung tatsächliches Nominal, Lots, Risikobetrag und Schutzorder getrennt kontrollieren.

Aus dem Repository-Stamm jeweils python -m unittest discover -s mit scripts/m13/gold, scripts/m13/inventory und scripts/m13/scanner als Verzeichnis ausführen. Die WLD-Tests gehören zu #2343.
