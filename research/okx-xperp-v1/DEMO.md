# Schritt 4 · Demo-Bot, gebaut und nicht gestartet

> **Zurückgestellt am 01.01.2027.** Stattdessen läuft ein Paper-Bot ohne Key: `scripts/research/trend_okx_paper.py`, Workflow `trend-okx-paper.yml`, Stand `okx-trend-paper.json` auf `paper-dashboard-data`.

Freigabe zum Bau durch Christoph am 01.01.2027: Stopp bei 30 % Rückgang, eigenes Unterkonto. **Der Start braucht eine weitere Freigabe.**

`scripts/research/trend_okx_demo_executor.py` handelt Teil A der [Vorregistrierung](../OKX-XPERP-V1-STEP2-PREREGISTRATION.md) auf OKX-EWR-Demo. Der Workflow `trend-okx-demo.yml` hat keinen Zeitplan. Von Hand gibt es nur `dry` und `kill`.

## Sicherungen

- Nur Demo: fester Host und Demo-Header wie bei D2. Jeder Lauf, auch der Not-Aus, verlangt genau die hinterlegte Konto-ID des Trend-Unterkontos. Abgelehnt werden Keys mit Auszahlungsrecht und das Hauptkonto.
- Fremde oder abweichende Positionen: keine Order, Fehlermeldung.
- Fehlt eine der 60 Tageskerzen: keine Order. Bestehende Positionen bleiben, das Modell aus Schritt 3 wäre hier ausgestiegen.
- BTC und ETH laufen getrennt: Ein Orderfehler bei einem Coin blockiert den anderen nicht.
- Eindeutige Order-IDs. Nach unklarer Antwort wird die Order gesucht, nicht wiederholt.
- Das Ledger rechnet mit echten Fills, Gebühren und Funding. Ein verlorener Stand wird aus der Orderhistorie ergänzt.
- 30 % unter dem Höchststand des Modellkontos: alles schließen und dauerhaft gestoppt. Geprüft wird viermal täglich, nicht laufend. Zwischen den Prüfungen kann der Verlust größer werden.

## Grenzen

- Nur mit einer nachgebauten Börse getestet, 17 Tests. Noch keine echte Demo-Order.
- GitHub startet geplante Läufe oft verspätet. Der Einstieg weicht dann von 00:10 UTC ab.
- Kein Stop-Loss an der Börse, denn die Regel sieht keinen vor.
- `meridian-kill-switch.yml` schließt nur D2. Dieser Bot hat seinen eigenen Not-Aus.

## Vor dem Start, durch Christoph

1. Im **echten** OKX-Konto ein Unterkonto anlegen. Im Demo-Modus geht das nicht, das Unterkonto lässt sich danach aber dort verwenden. Kein echtes Geld darauf überweisen.
2. Zum Unterkonto wechseln, Demo-Handel öffnen, dort einen Demo-API-Key mit Lesen und Handeln anlegen, ohne Auszahlung. Derivate und Netto-Positionsmodus einstellen.
3. Als GitHub-Secrets speichern: `OKX_TREND_DEMO_API_KEY`, `OKX_TREND_DEMO_SECRET_KEY`, `OKX_TREND_DEMO_PASSPHRASE` und `OKX_TREND_DEMO_UID` (UID des Unterkontos).
4. Nach dem Merge den Workflow einmal mit `dry` starten.
5. Startfreigabe. Der Zeitplan kommt dann in einem eigenen PR.
