# QF51–59 · Gemeinsames Verlustbudget für ALGO und WLD

[Festlegung #3321](https://github.com/Achi1984/meridian/issues/3321#issuecomment-8249027798) · [QF41-Basis](https://github.com/Achi1984/meridian/tree/4654787a37e6f1995669eea23868147a9a7f4679/research/qf41) · [QF60 in iOS](https://github.com/Achi1984/meridian/pull/3327)

## QF51–54 · Historische Diagnose

39 abgeschlossene Modellanfragen, dieselben EWMA-Anforderungen wie in QF31. Die offene WLD-Position außerhalb des Fensters bleibt separat. 10 USDT sind eine vorab gewählte Modellannahme. 5 % Gegenbewegung plus 0,5 % Schließungskosten ergeben höchstens 10 / 0,055 USDT gemeinsames Bruttonominal. Im Replay wird mit voller Genauigkeit gerechnet. Die native Prüfung rundet vorsichtig auf 181,81 USDT ab. Ohne Hebelerhöhung oder Verrechnung gegenläufiger Nominale.

| Kennzahl in USDT, soweit nicht anders angegeben | QF31 joint | Gemeinsames Budget |
|---|---:|---:|
| Spitze Bruttonominal | 1.000,00 | 181,82 |
| Summe Einstiegsnominale | 9.464,92 | 2.405,20 |
| Netto | 61,70 | 14,67 |
| Netto bei zusätzlichem Kostenstress | 46,99 | 9,98 |
| Größter offener Verlust, ALGO | 18,05 | 2,79 |
| Größter offener Verlust, WLD | 1,90 | 1,90 |
| Größter offener Verlust im Portfolio | 17,12 | 2,62 |
| Rückgang vom bisherigen Höchststand | 33,08 | 6,61 |
| Minuten mit mindestens 10 USDT Verlust je Asset oder insgesamt | 54 | 0 |
| Stressverlust bei 10 % plus Kosten | 105,00 | 19,09 |

Acht zeitgleiche ALGO-Paare werden zu acht Positionen mit jeweils zwei Ausstiegsteilen. Pro Position gilt die größere EWMA-Anfrage, die Aufteilung erfolgt proportional. Solange ein Teil aktiv bleibt, scheidet ein neuer ALGO-Einstieg aus. Das betrifft den zusätzlichen ALGO-120-Einstieg bei 1797982200000 ms (einziger zeitlich eigenständiger ALGO-120-Antrag). Ein WLD-Einstieg bleibt wie in joint ohne Budget. Belegte Volumina werden pro Teil bei dessen Modellende frei, ohne Aufstockung. Die Reservierungsintervalle aus QF31 sind unabhängig von der rekonstruierten WLD-Berührung in QF41.

Die Werte in lots.csv sind USDT vor Börsenrundung. Netto linear einschließlich gebuchter Kosten. Stressnetto zieht die Spalte cost aus QF31 erneut anteilig ab. Keine tatsächlichen Fills. Der niedrigere Einsatz und die Gruppierung ändern sich gemeinsam. Dieser Vergleich isoliert keinen Renditevorteil der Gruppierung.

## QF55–56 · Markpreise und Sperre

10.515 bestätigte OKX-Markpreiskerzen für ALGO-USDT-SWAP und WLD-USDT-SWAP. Vollständigkeit gegen die belegten Zeitintervalle geprüft. QF41 bestimmt die Austritte weiterhin anhand von Handelskerzen. Bewertet wird am Minutenschluss zum Markpreis. Netto ersetzt den offenen Wert bei Abschluss. Daher unterscheiden sich auch die Referenzwerte von der früheren Bewertung zu Handelspreisen. Unterminütige Verluste sind nicht erfasst.

Die Warnregel summiert die offenen Kursgewinne und -verluste je Basiswert sowie insgesamt. Erreicht eine der drei Verlustgrößen 10 USDT, bleibt die Sperre bis zur vollständigen Glattstellung gesetzt. Fehlende Daten lösen sie nicht. Drei Warnphasen in joint dienen nur zur Diagnose der unveränderten Referenz. Im neuen Modell trat keine auf. Keine erzwungenen Ausstiege oder Eingriffe in die Konten. Ein 10-%-Schock zeigt, warum die Schwelle keinen maximalen Verlust garantiert.

zero_buffer_shock und buffer beschreiben nur das QF41-Szenario mit 1.000 USDT Sicherheiten und 1 % Erhaltung auf Spitzenvolumen. Tatsächliche historische Liquidationspreise und kontospezifische Marginstufen fehlen. liquidation_distance setzt bestätigte, zeitgleiche Preise derselben Position voraus. Unbekannte Abstände bleiben leer.

## QF57–59 · Ausführbarkeit und Vorwärtsdaten

Die Einstiege wurden bei ALGO 120/240 und WLD im Median 26,93 / 25,61 / 14,04 Minuten später protokolliert. Die WLD-Ausstiegszeit bezieht sich auf den Kerzenanfang. Die Zeitmaße sind keine gemessenen Orderlaufzeiten. Keine der 78 Seiten enthält eine bestätigte Ausführung.

Die [separate Momentaufnahme aus TS71](https://github.com/Achi1984/meridian/blob/3e005060e1bedf54d1c6ceac793b6ddc668fe889/research/ts71/depth.json) prüft nur das technische Volumen. Für ALGO waren am Ask für 154 ganze Kontrakte zwei Stufen erforderlich. WLD ist zusätzlich auf 100 USDT begrenzt. Keine Verknüpfung dieser Preise mit historischen Signalen.

forward_week prüft vollständige UTC-Wochen ab Montag, 04.01.2027, je Minute drei explizite Datensätze mit Zeitkette, gültigem Buch und Markpreis. Gemeldete Aufträge benötigen Ausführungsbelege. Der Test prüft die Struktur und ersetzt keine externe Bestätigung. Am 31.12.2026 null abgeschlossene Wochen, keine Vorwärtsrendite und kein laufender Sammler. Die 39 bekannten Abschlüsse sind Entwicklungsdaten.

## Reproduktion

Python 3.11+ mit Standardbibliothek aus research/qf51. Zeitstempel in Unix-Millisekunden.

    python -B -m unittest
    python -B shared.py > /tmp/qf51.json
    cmp report.json /tmp/qf51.json
    python -B evidence.py > /tmp/qf58.json
    cmp evidence.json /tmp/qf58.json

Optionaler neuer Abruf mit curl über python -B collect_marks.py /tmp/marks51.csv. Die archivierten Dateien bleiben unverändert.

Copilot #3324 bei 226583a4135057957cd8b5523da9e4d4ede53c5c bestätigt alle 39 Zuteilungen auf neutralem Preispfad bis 1,5e−14 USDT. Seine Warnregel summiert einzelne Verlustbeträge, deshalb wird nur die Zuteilung verglichen. Claude #3323 hielt im ersten Lauf den vollen Betrag bis zum letzten Teilausstieg. Das ergab 15,40 statt 14,67 USDT. Mit Freigabe je Originalintervall reproduziert das korrigierte Skript 14,67 und 9,98 USDT. Keine Parameterauswahl.
