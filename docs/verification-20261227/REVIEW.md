# Ergänzende Prüfung der simulierten Risikogrenzen

Getrennter Codex-Prüfer, keine Claude-Abnahme. Die Testfolge ist synthetisch und berührt keine Konten. Lokal mit `python independent_wall.py` ausführen. Der Prüfer erzeugt zunächst alle Rohereignisse und Sollspuren ohne Import der Implementierung. Die Referenz verbucht Einzelunzen, protokolliert vorzeichenbehaftete Ausführungen und vergleicht Verlustquoten als Brüche. Der anschließende Vergleich prüft Entscheidung, Sperrgrund, Bestand und beide Reservierungen nach jedem Ereignis.

Entdeckter Fehler im ersten Entwurf: Erhöhung A, neue Ereignis-ID mit derselben Order-ID A und bestätigtem Rückgang auf 85 % vom Hoch, dann Erholung und Erhöhung B. Die Duplikatprüfung übersprang die Verlustprüfung. B wurde erneut reserviert. Nach Korrektur sperrt bereits die zweite Nachricht, B bleibt gesperrt.

Ergebnis nach Korrektur: 23 Journale mit 73 Ereignissen, keine Abweichungen. Die Fälle umfassen auch Volllast mit Teilfüllungen, konkurrierende Reduktionen, verschiedene Limitpreise, Zeitfehler, Altersgrenzen, ungültigen Tageswechsel im Kontowert, Stopausfall, Timeout mit späterer Ausführung und Überfüllung. Der Prüfer deckt ausschließlich die erzeugten Fälle ab. Die Prüfung umfasst keine echte Ausführung, keine Broker-Garantien und keine vollständige Abnahme des separaten Vorentwurfs aus #3032.

- SHA-256 der Rohfolgen: `780abad16234c32eabae7018057676bc7c26c7289e679573c55401b744301f90`
- SHA-256 der Sollspuren: `82343a78db907df08b52e976cec00809350d37f0d2b7c9e67a77ae0a72c02db4`
