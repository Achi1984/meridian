# M22.51–60 · Zusätzliche Kostenprüfung

Stand 27. Dezember 2026. Nur bestehende Paperjournale. In der Stressrechnung bleiben Mengen, Preise und Funding gleich. Der ausgewiesene Kostenansatz je Seite verdoppelt sich. Eine positive Fundingzahl in der Ausgabe steht für eine Gutschrift. Die Prüfung kontrolliert die protokollierte Abrechnung. Die Daten belegen keine realen Börsenfüllungen.

| Gruppe | Nachrechnung | Befund |
|---|---|---|
| Maker108 | 37 virtuelle Orders, 22 Füllungen und Ausstiege, darunter 3 Teilfüllungen, 15 verfallen | 2 Basispunkte Einstieg, 7 Ausstieg. 37 Fundingereignisse anhand Menge, Preis und Satz geprüft. Bereits vor Kosten negativ. |
| Corr und Portfolio | 8 und 9 abgeschlossene Paare | Je 7 Basispunkte pro Seite. Beide bereits vor Kosten negativ. |
| MR07–10 | 5 offene Bewertungen, kein Abschluss | 8 Basispunkte je Seite inklusive Ausstiegsreserve. MR08 und MR09 bewerten dieselbe Position. |
| Volumen | 6 abgeschlossene Paare | 8 Basispunkte je Seite. Vor und nach Kosten negativ. |
| Kaskadenvergleich | 17 abgeschlossene Paare und 1 offene Bewertung | 8 Basispunkte je Seite. Der knappe Überschuss einschließlich offener Position kippt bei doppelten Kosten ins Minus. |

Für sämtliche Makerorders stimmen die ursprünglichen Aufträge mit den Daten bei Füllung oder Verfall überein. Bei den 22 gefüllten Orders betrug die mediane Zeit bis zur ersten simulierten Füllung 78,42 Sekunden. Die zugehörigen Buchdaten waren bei Auftragserstellung im Median 120 Millisekunden alt. Warteschlangenposition und handelbare Menge lassen sich ohne unabhängigen Marktfeed nicht bestätigen.

Bei allen 24 Volumen- und Kaskadeneinstiegen entspricht der Long-Einstieg dem dokumentierten Briefkurs und der Short-Einstieg dem Geldkurs. Zwischen Signalzeitstempel und Beobachtung liegen im Median 389 bzw. 324 Sekunden. Das Buch selbst ist dabei im Median 280 bzw. 246 Millisekunden alt. Der Zeitabstand umfasst auch die Beobachtungsfrequenz. Er misst keine isolierte Netzwerklatenz. Die Ausstiege haben keinen gleichwertigen unabhängigen Kursnachweis.

Funding außerhalb von Maker108 wird aus den Positionsdaten übernommen. Die Vollständigkeit des Zahlungsstroms bleibt ungeprüft. Konten, Zeiträume und Signale können sich überschneiden. Deshalb werden die Gewinne nicht addiert.

## Private Nachrechnung

Die sieben zugehörigen Zweigstände sind in [paper51.md](paper51.md) beschrieben. SNAPSHOT enthält je Zweigname state.json und bei den beiden Körben und Maker108 außerdem events/*.json. VOLUME ist der private Export von state.json aus v12-volume176 bei Commit 9c3e06a1a7a877c4cd5bb2269435c598a941bd5d. Die Buch- und Signaldaten des Volumenvergleichs stammen aus diesem Export. Der Lauf verwendet keine nachträglichen Fälligkeitstermine zur Bewertung. Kontodaten und Konsolenausgabe bleiben außerhalb des Repositories.

```sh
python -m unittest test_other51
python other51.py "$SNAPSHOT" < "$VOLUME"
```
