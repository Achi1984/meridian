# ECO51–55 · Betriebsprüfung vom 27.12.2026

Nur bereits verbuchte Ereignisse. Keine Strategievarianten, Parameterwahl, Orders oder Aktivierungen. Entwicklung bis 30.11.2026. M19.183 und Sperre 2027 unverändert. Keine Freigabe.

## Reproduktion

Python 3.11+ mit Standardbibliothek im Verzeichnis end55 des privaten Pakets. Der GitHub-Zweig enthält nur Prüfcode und Dokumentation. Alle Schritte werden lokal ausgeführt.

    sha256sum -c SHA256SUMS
    python -B -m unittest -q
    for s in wld51 receive52 sizing53 costs54 gate55; do
      python -B "$s.py" > "/tmp/$s.json" || exit 1
      f=$s
      if [ "$s" = sizing53 ]; then f=sizes53; fi
      cmp "/tmp/$s.json" "../$f.json" || exit 1
    done
    python -B report55.py > /tmp/eco55.html
    python -B reference55.py ../references55/cost_decomposition.py ../references55/ledger.py

ECO51 prüft den 48-Kerzen-Kanal und den ersten Stopphandel aus OKX-Handelsdateien. Ein Handel belegt keine Ausführung der eigenen Order. Die spätere Buchung ist eine Eigenschaft des Kerzenmodells.

ECO52 verknüpft die ausgecheckte Ledger-Revision mit dem früheren Checkpoint und dessen Jobausgabe. Der SHA-256-Abgleich umfasst die 97 Kerzen und Fundingdaten. Der vorherige Ausgabezeitpunkt ist eine obere Grenze für das Vorliegen der Signaleingaben. Er beweist weder einen Signalversand noch die Verfügbarkeit des nächsten Eröffnungspreises.

ECO53 prüft die gerundeten Mengen aus ECO35 gegen die ersten Trades und die gespeicherten ECO50-Zeitpunkte. Die Nominale von 1000 und 100 USDT dienen der Budgetkontrolle. Gebühren werden zusätzlich ausgewiesen. Weder Hebel noch tatsächliche Margin sind daraus ableitbar.

ECO54 stimmt die ECO40-Buchreferenz mit Gebühren und Funding ab. Ohne belegte Zurechnung aller sechs Betriebsarten bleibt das Gesamtergebnis offen. Die externe Postfachsuche ist kein Bestandteil der Offline-Reproduktion. ECO55 prüft Zeitfolge und Marktpreise, ohne alternative Ein- oder Ausstiege zu berechnen.

Die archivierten Module aus Claude PR 2659 und Copilot Commit 6ecd6b0c057bbfd9f7313a0bb8aab90089de834c werden nur für 81 künstliche Long-Fälle verwendet. Die 500er-Grenze im Test gehört zum Copilot-Prüfmodul. Externe Prüfung der echten Ereignisse offen.
