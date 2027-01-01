# QF135–139 · Unabhängige synthetische Gegenrechnung

Offline-Referenz für #3397 und #3396. Ausschließlich künstliche Eingaben; kein
Abruf, keine Order, kein Bot, keine Änderung der Reservierung oder Wiederanlage.
Keine Aussage über tatsächliche Ausführungen, Strategieertrag oder Funding.
Die Regeln und Kosten stehen vor dem Test fest; die Tests sind keine Backtests.

`portfolio` erhält bereits eindeutig auf QF101-Positionen abgeglichene
Reservierungen und vorläufige Warnungen. `start`, `journal`, `at` und die
Buchzeiten sind UTC-Millisekunden; `at` ist ausschließlich der tatsächliche
Empfang der Warnung, nicht ihre Modellkerze. `journal` ist der Empfang der
späteren Journalmeldung. Das Beobachtungsfenster ist links
geschlossen und rechts offen. Jede Position hat eine eindeutige `id`, einen
Arm, Richtung (`1` Long, `-1` Short), Einstiegspreis und reserviertes Nominal.
Eine Warnung referenziert `position`, `at` und `provisional`. Die Klassifikation
als bestätigte Warnung oder Fehlalarm ist keine Auswahlbedingung. Die erste
vorläufige Warnung innerhalb der Positionslaufzeit und des Fensters zählt;
spätere Warnungen ersetzen weder sie noch ihren fehlenden Preis. Warnungen vor
dem Fenster werden nicht betrachtet; daraus lässt sich keine erste Warnung über
die gesamte Positionslaufzeit ableiten.

Bücher tragen Asset, Anfrage-, Börsen- und Empfangszeit (`request`, `asof`,
`received`) sowie je 20 streng sortierte `(Preis, ganze Kontrakte)`-Ebenen
`bids` und `asks`. Pro Zeitpunkt zählt die erste Anfrage danach. Ungültige
erste Bücher bleiben ungültig. Strikt müssen Anfrage und Empfang in derselben
UTC-Minute liegen; diagnostisch höchstens 60 Sekunden nach dem Zeitpunkt. Die
Börsenzeit muss ebenfalls danach liegen. Das vollständige Zeitfenster muss
vor dem exklusiven Beobachtungsende `until` liegen.

Die Kontraktzahl ist abgerundetes Nominal / (Einstiegspreis × Kontraktwert),
auf beiden Seiten identisch. Long verkauft Bids, Short kauft Asks; 20 Ebenen
werden nacheinander verbraucht. ALGO-Kontraktwert 10, Gebühr 0,07 %; WLD
Kontraktwert 1, Gebühr 0,08 %. Netto ist der vorzeichenbehaftete
Ausstiegszahlungsstrom abzüglich Gebühr, ohne zusätzlichen Spread-Abzug.
Die Differenz ist **früh minus später**, vor Funding; gleiche Einstiegskosten
fallen heraus. Gleiche Anfrage- oder Börsenzeit für dasselbe Asset sperrt die
gemeinsame Buchnutzung. Ob verschiedene Zeitpunkte dieselbe unveränderte
Liquidität zeigen, ist unbekannt.

Primär ist `summaries["journal"]["strict"]`. Journal mit 60-Sekunden-Fenster
und 15/30/60 Minuten nach Warnung, jeweils strikt und diagnostisch, sind
separate hypothetische Vergleiche und dürfen nicht addiert werden. Jede
Kombination zeigt ausgewählte und gepaarte Positionen sowie Ausfälle. Ein
Gesamtwert entsteht nur bei mindestens einer ausgewählten Position, vollständig
abgelaufenem Warnfenster, ausdrücklich bestätigter Warnabdeckung und allen
benötigten Paaren. Fehlende Journale, Buchdaten, Tiefe oder Mengen bleiben
offen; `warnings_complete` ist eine Eingabeannahme, kein eigener Nachweis.
Die Referenz prüft weder Positionszuordnung noch Vollständigkeit des Archivs.
Ergebnisse sind Python-`Decimal`-Werte, keine JSON-Ausgabe.

```sh
cd research/qf131-copilot
python3 -B -m unittest -v
```
