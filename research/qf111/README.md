# QF111–120 · Früher Ausstieg und spätere Papiermeldung

Festlegung #3382. Ausschließlich Diagnose mit öffentlichem Orderbuch. Keine geänderte Handelsentscheidung oder vorzeitige Risikofreigabe. Keine Optimierung. Keine Aussage über die Rendite einer neuen Strategie.

## QF111–113 · Erkennung und Abgleich

Ein QF81-Signal wird über Arm, Modellkerze, Ausstieg und ursprüngliche Richtung mit QF91 verknüpft. Es zählt der erste gemeldete Vorgang, einschließlich vorläufiger Beobachtungen. Spätere Wiederholungen verbessern seinen Preis nicht. Bei fehlender Minute zwischen Kerzenbeginn und Erkennung, nicht passender Vorposition, abweichendem Grund, noch unbekanntem Einstieg oder nachgeholtem Ausstieg erfolgt kein Preisvergleich. Ungemeldete Modellereignisse und reine Journalereignisse bleiben sichtbar. Die Uhrzeit ist die letzte Eingangszeit der erforderlichen Daten. ALGO verwendet als spätere Meldung das Ende der Git-Commit-Sekunde, WLD die Empfangszeit im Journal. Beide sind keine Börsenzeit eines Fills.

## QF114–117 · Preise nach Kosten

Die reservierte QF101-Größe wird durch Einstiegspreis und Kontraktwert geteilt und auf ganze Kontrakte abgerundet. Für beide Zeitpunkte gilt dieselbe Menge. Long verkauft auf den Geldseiten, Short kauft auf den Briefseiten zurück. Die 20 Ebenen werden der Reihe nach verbraucht. Im mengengewichteten Preis sind Spread und Tiefeneffekt enthalten. ALGO-Gebühr 0,07 Prozent je Ausstieg, WLD 0,08 Prozent. Der ursprüngliche WLD-Modellaufschlag wird nicht erneut abgezogen. Net ist der vorzeichenbehaftete Zahlungsstrom des Ausstiegs nach dieser Gebühr. Positives net_delta bedeutet günstigeren frühen Ausstieg. Identische Einstiegskosten fallen aus der Differenz. Unterschiedliches Funding, tatsächliche Latenz, weitere Slippage und Ausführungen sind nicht nachgewiesen. Kein Nettoergebnis eines ganzen Trades.

Strikt zählt die erste nach der jeweiligen Meldung angefragte Probe in derselben UTC-Minute. Getrennt davon gilt ein Diagnosefenster von höchstens 60 Sekunden ab der Meldung. Die Buchzeit muss jeweils nach der Meldung liegen, der Empfang im Fenster. Die erste ungeeignete Anfrage wird nicht ersetzt. Sind frühe Daten erst nach der späteren Meldung verfügbar, wird kein Paar gewertet. Dasselbe Buch darf nicht mehrfach als Liquidität dienen. Fehlende Preise bleiben offen.

## QF118–120 · Betrieb und Nachweise

Der bestehende QF81-Beobachter schreibt weiterhin direkt in seine Datei. Ein getrennter Leser nimmt nach der Ausgabe mit 0,5 Sekunden Abstand und erneut ab Sekunde 38 eine öffentliche Buchprobe für beide Instrumente. Der zweite Zeitpunkt liegt 30 Sekunden nach der QF81-Zielzeit. Ausgelassene Minuten werden nicht rekonstruiert. Die zusätzliche Datei exit-books.jsonl hat keine QF71-Zulassung. QF71 und alle Paperbots bleiben unverändert.

Der neue Bericht liest abgeschlossene planmäßige Erstläufe auf main aus einem rollierenden 48-Stunden-Fenster. Überlappungen von Tagesberichten sind keine unabhängigen Fälle. Laufende Artefakte können noch fehlen. Bei Integration und danach täglich um 06:49 UTC wird ein 30 Tage verfügbares Artefakt erstellt. PR und manueller Aufruf testen ohne Archiv. Bei WLD am 31.12.2026 lag die erste QF71-Abfrage der Erkennungsminute bereits vor dem Stop. Die spätere Diagnoseprobe ist kein Ersatz für die strikte Prüfung.

Lokal mit Python 3.11+ in research/qf111

```sh
python3 -B -m unittest
python3 -B exits.py > audit.json
```
