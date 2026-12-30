# Top 100 · Vier Prüfstände am 30.12.2026

**Alle vier Konten sind als Zwischenstand gesichert.** Sie liefern Vergleichsdaten in einem gemeinsamen Lauf. Ein Abschalten des Gesamtjobs würde auch andere Vergleiche unterbrechen. Es wurde kein Konto gestoppt und keine Position geschlossen.

Öffentlicher Datenstand `paper-dashboard-data@bb7e6796032b8518ccc7fa0f5462fa855d70a76e`, 22:31:57 bis 22:32:00 UTC. Je Konto 1.000 USDT Startkapital. Runner begann am 05.12., Early am 06.12. und die beiden Breadth-Konten am 10.12. Die Zeitfenster unterscheiden sich. Konten mit denselben Signalen sind keine unabhängigen Stichproben.

| Konto | Abschlüsse | Offen | Realisiert | Mit offenen Positionen | Profitfaktor realisiert | Gebühren auf Abschlüsse |
|---|---:|---:|---:|---:|---:|---:|
| Runner | 98 | 5 | −37,87 | −16,04 | 0,794 | 39,16 |
| Early | 58 | 1 | −53,85 | −54,47 | 0,640 | 23,12 |
| Breadth original | 82 | 5 | −50,82 | −28,94 | 0,690 | 32,73 |
| Breadth noUsdPegs | 82 | 5 | −58,13 | −36,25 | 0,651 | 32,72 |

Alle Beträge in USDT. Der letzte Kontowert wird als Bargeld plus beobachteter Nettoerlös der offenen Mengen berechnet. Die Spalte mit offenen Positionen zieht davon 1.000 USDT ab. Der Profitfaktor teilt die positiven abgeschlossenen Ergebnisse durch den Betrag der negativen.

## Wo sich eine Prüfung lohnt

- **Kosten.** Das Modell berechnet pro Seite 20 Basispunkte. Die Kaufgebühr in Basiswährung ist zum durchschnittlichen Kaufpreis umgerechnet. Addiert man allein die Gebühren auf die realisierten Ergebnisse zurück, verbleiben +1,30 / −30,73 / −18,09 / −25,41 USDT in Tabellenreihenfolge. Beim Runner liegen die modellierten Gebühren damit in der Größenordnung des Verlusts. Der Vergleich hält Mengen, Ausstiege und Gebühreneffekte auf die Stopps konstant. Er simuliert keinen anderen Tarif.
- **Einstieg.** Zwischen Erkennung und gebuchtem Einstieg liegen bei den abgeschlossenen Trades im Median 29,91 / 0,45 / 33,63 / 33,63 Sekunden. Die Signalquellen unterscheiden sich. In den acht beidseitig abgeschlossenen Paaren des gespeicherten Early-Vergleichs liegt Early insgesamt 9,12 USDT hinter dem Ausbruchsmodell. Erst weitere gemeinsame Beobachtungen könnten die Aussage stützen.
- **Ausstieg.** Die 54 Stoppausstiege im Runner ergeben −141,67 USDT, die 44 Zeitabläufe +103,80 USDT. Early verzeichnet 47 Stopps mit −122,79 und elf Zeitabläufe mit +68,95 USDT. Die Stopps enthalten auch nachgezogene Gewinnstopps. Ein sinnvoller nächster Prüfschritt wäre der Abstand vom Stopplevel bis zum ersten ausführbaren Preis, getrennt nach Beobachtungslücken. Diese Zahlen rechtfertigen kein Verschieben der Stopps.
- **Marktbreite.** Bei noUsdPegs entfallen −37,17 USDT auf 29 Abschlüsse ohne steigende Mehrheit und −6,94 USDT auf 45 mit Mehrheit. Acht weitere Abschlüsse haben keine zuordenbare Momentaufnahme. Verwendet wurden nur vor dem Signal protokollierte Stimmen zur identischen Ereignis-ID. Für Early fehlt diese Zuordnung vollständig. Die Gruppen vergleichen unterschiedliche Signale und belegen keine Kausalwirkung.

## Warum die Konten getrennt erhalten bleiben

Runner ist die Referenz für den gepaarten Early-Vergleich und die Kapazitätsanalyse. Early liefert die zweite Seite der Paare. Breadth original dient der Abdeckungsprüfung und isoliert zusammen mit noUsdPegs den Stablecoin-Ausschluss. NoUsdPegs ist zugleich die direkte Kontrolle für den dritten Arm mit zusätzlicher Marktbreite. Dieser dritte Arm hat 59 Abschlüsse, +15,92 USDT realisiert und +22,34 USDT einschließlich offener Positionen. Ohne seinen besten Coin verbleiben laut Bericht +1,32 USDT. Die gesonderte Stable-A/B-Kohorte ist hiervon unabhängig geführt.

## Beleg und Grenzen

Alle 320 abgeschlossenen Buchungen und 16 offenen Bewertungsbelege stimmen mit dem jeweiligen Konto überein. Für jede offene Menge liegt ein vollständiger Geldseitenwert vor, am jeweiligen Stichtag maximal 1.631 Millisekunden alt. Diese Beobachtungen bleiben offen. Es gibt keine nachträglich eingesetzten Kurse.

- Runner verzeichnet vier, Early keine, Breadth original drei und noUsdPegs vier abgeschlossene Positionen mit zeitweiligen Lücken beim Ausstiegskurs. Die beiden Breadth-Konten melden zwei bzw. drei historische Zeitpunkte ohne vollständige Gesamtbewertung. Für Runner und Early fehlt dieser historische Zähler.
- Bei RLUSD im Runner fehlen der Referenzschluss und das gesonderte erste Orderbuch im Entscheidungsprotokoll. Die Kaufquittung und der Ausstieg sind vorhanden. Für den gemeinsamen OKB-Einstieg in Runner und beiden Breadth-Konten fehlt der vorherige Referenzschluss. Ein lückenloser Kursverlauf oder sämtliche Preisstufen lassen sich aus den Mengen und Erlösen nicht rekonstruieren.
- Die vier Verzeichnisse unter `archive/paper-bots/top100-runner-*/core` enthalten jeweils den gekennzeichneten Prüfstand, Handelsjournal, Positionen, Kennzahlen, öffentliche Originalberichte, Regelcode und ein SHA-256-Manifest. Die gemeinsame Breadth-Datei enthält auch die Vergleichskonten. Die berechneten Kennzahlen werden je Konto getrennt geführt. Die Daten stammen aus den in `scripts/paper_archive/pins.json` festgeschriebenen Commits. Eine eigene Stoppbestätigung gibt es für diese vier Konten nicht.

Mit lokal vorhandenen Git-Objekten lassen sich die Dateien im Projektstamm erneut erzeugen und prüfen.

```sh
python3 scripts/paper_archive/runner_review.py --repo . --output rest-output
python3 scripts/paper_archive/runner_review.py --output rest-output --verify
python3 -m unittest discover -s scripts/paper_archive -p 'test_runner_review.py'
```
