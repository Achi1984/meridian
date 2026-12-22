# V12.83–87 · Betrieb der 13 Reversal-Konten

[Kontenübersicht](https://github.com/Achi1984/meridian/blob/v12-reversal-board/Dashboard.md) · [Prüfläufe](https://github.com/Achi1984/meridian/actions/workflows/reversal-board.yml)

Alle 15 Minuten prüft der Bericht unabhängig die letzten beiden abgeschlossenen planmäßigen Workflow-Läufe und den Datenstand. Die vier neuen 480-Minuten-Konten starten zum 21.12.2026 um 13:30 Uhr Wiener Zeit. ENA und LTC laufen als Paperbots, ICP und ETC als Vorwärtstests. Jede Simulation hat 1.000 USDT Startkapital. ETC und LTC bleiben bei 240 Minuten separate Vorwärtstests. Die neun bisherigen Drawdown-Reihen bleiben erhalten. Für die neuen vier beginnt die Messung mit der ersten gültigen Dashboard-Stichprobe. Der Abruf versucht GitHub-Lesefehler maximal dreimal. Bei einem Alarm veröffentlicht der Workflow zuerst den Bericht und markiert dann den Lauf als fehlgeschlagen. GitHub-Benachrichtigungen hängen von den persönlichen Einstellungen ab.

## Wiederanlauf

- Bei Zeitüberschreitung oder Rate Limit holt der reguläre Kontolauf ab dem letzten gespeicherten Zeitpunkt nach. Der Bericht erkennt die Erholung. Ein einzelner fehlgeschlagener Planlauf bleibt sichtbar. Auch zusätzliche Jobs wie Orderbuchaufzeichnungen können einen Workflow fehlschlagen lassen.
- Bei zwei erfolglosen Läufen oder fehlender Aktualität im verlinkten Workflow den ersten fehlerhaften Schritt prüfen. Bei STOP bleibt die Sperre bestehen. Bei Konflikten den neuesten Ledger und die Ereignisse prüfen. Keinen früheren Stand erzwingen.
- Bei revidierten Kerzen, einer Funding-Umstellung oder einer dauerhaften Lücke den letzten gültigen Commit sichern und den betroffenen Zeitraum mit bestätigten Börsendaten in einer separaten Kopie rekonstruieren. Vor Freigabe müssen Zeitraster, Funding-Zeitpunkte, Position, Kapital und letzte Ereignis-ID übereinstimmen. Bei echtem Intervallwechsel ist eine separat getestete Anpassung des Datenimports nötig. Keine Nullwerte erfinden und keinen Zeitstempel weiterschieben. Der Wächter kann unklare Kontobuchungen nicht eigenständig reparieren.
- Bleibt der Abrufzeitpunkt des Dashboards stehen, den Dashboard-Workflow prüfen. Ein ausgefallener GitHub-Scheduler wird durch denselben Scheduler nicht unabhängig erkannt.

Alle 26 Abfragen teilen sich 240 Sekunden. Der Abruf der Kontodateien verwendet das Raw-Format. Ist das Zeitbudget erschöpft, erscheinen die noch offenen Prüfungen als fehlend. Bei jedem weiteren betroffenen Planlauf bleibt der Alarm sichtbar.

Vor einem Rückbau auf die frühere Neun-Konten-Anzeige die komplette Historie im Dashboard-Zweig sichern und für die alte Anzeige eine Kopie mit ausschließlich den ursprünglichen neun Schlüsseln ohne die vier neuen Einträge mit der Endung `-480` bereitstellen. Die alte Anzeige lehnt zusätzliche Schlüssel ab. Dabei keine Konto-Zweige ändern.
