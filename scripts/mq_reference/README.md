# MQ01–05 · Unabhängige Referenz zur statistischen Prüfung

Isolierter Offline-Entwurf, nie mergen. Keine Rohdaten, keine Änderungen an Bots, Konten, Orders. Daten ab 01.01.2027 (Europe/Vienna) gesperrt. Keine Optimierung.

`reference.py`: `dsr(returns, trials, variance)` – Deflated Sharpe Ratio nach Bailey/Lopez de Prado (2014), nur Standardbibliothek.
Eingaben: wöchentliche Dezimalrenditen, Zahl hypothetisch unabhängiger Versuche, Varianz der nicht annualisierten Sharpe-Ratios zwischen Versuchen.
Sharpe mit Stichprobenstd (n−1); Schiefe und Pearson-Kurtosis (Normal = 3) als unkorrigierte zentrale standardisierte Momente (Divisor n). Bei einem Versuch ist SR0 = 0 (reines PSR gegen 0).
Test: `python3 -m unittest discover -s scripts/mq_reference`. Die Tests prüfen handgerechnete Momente, SR0, Monotonie, Skaleninvarianz und Fehlerfälle; es gibt keinen externen Referenzwert.

## Grenzen
- **Korrelierte Versuche:** `trials` muss die effektive Zahl unabhängiger Versuche sein. Korrelierte Varianten (z. B. Kosten-/Richtungsstufen, überlappende Zeiträume) zählen nicht voll; ein zu großes N überdeflationiert, ein zu kleines unterdeflationiert. `variance` muss aus denselben Versuchen stammen.
- **Wochen nach Einstieg:** DSR nimmt unabhängige, identisch verteilte Wochen an. Serielle Abhängigkeit, Leerwochen und kurze Historien (Schätzfehler von Schiefe/Kurtosis bei T < ~50) machen das Ergebnis unsicher. Wochen vor dem Einstieg zählen nicht mit.
- **Auswahl:** Die Formel setzt voraus, dass der betrachtete Versuch der beste von N ist. Wurde nach anderen Kriterien oder mehrstufig ausgewählt, ist N nicht rekonstruierbar.
- **Fehlende Daten:** Fehlende Wochen dürfen nicht stillschweigend weggelassen oder als 0 gesetzt werden. Beides verändert Mittel, Streuung und T. `dsr` lehnt NaN/inf ab.
- DSR ist eine Wahrscheinlichkeit unter Modellannahmen, kein Konfidenzintervall für künftige Renditen.

## Kritik an MQ01–05 auf Basis von #2558
Der Wortlaut von MQ01–05 liegt im Repo nicht vor. Grundlage ist nur die Beschreibung von #2558 (scripts/m1821/README.md, keine Rohdaten geladen). Die Punkte gelten für MQ01–05 nur, soweit sie diese Methodik übernehmen.
- **PBO:** In #2558 wird keine Wahrscheinlichkeit der Überanpassung berechnet. Es gibt nur 4 feste Platzvergaben (A, R, U, G), die nicht als Versuchsmenge mit Rangverlust In-/Out-of-Sample (CSCV) angelegt sind. Zwei feste Zeiträume (früh/spät) liefern höchstens eine Aufteilung, keine PBO-Verteilung. Wer PBO angibt, braucht Konfigurationsmatrix, Zahl der Splits und Rang-Logik. Die Zeiträume sind laut Text „aus früheren Untersuchungen bekannt“, also nicht unberührt.
- **Ausführung:** Kosten nur als Rate, Stufe 1× und 2×; Zwangsabschlag und Funding bleiben fix. Slippage und Teilausführungen hängen nicht von Größe oder Liquidität ab, Delistings sind unterrepräsentiert (im Text selbst genannt). 1.290 + 151 von 16.568 Fällen entfallen, ohne Test, ob das selektiv ist. Zufallspfade sind Kontrollverteilung auf derselben Historie, kein Beleg für Ausführbarkeit.
- **Portfoliogewichte:** Die Gewichtung hängt von freien Plätzen, Größe und Verlauf ab und ist damit endogen. Die Autoren halten selbst fest, dass keine kausale Rangordnung möglich ist. Positiv: Gleichgewichtung G und Extremgewinnentfernung sind als Gegenprobe da. Aber: Die Entfernung der besten Wochen/Trades kippt alle Short-Ergebnisse ins Negative (−81 bis −162 USDT) – der Gewinn hängt an wenigen Ereignissen. Kontrast in der Ergebnistabelle: Short 2× früh −24,85 bis +34,58 je Verfahren, also Vorzeichen nicht stabil.
- **Inferenz:** 160 Tests mit Holm, kleinstes korrigiertes p = 0,4128: Der Befund lautet „kein Vorteil“, nicht „gleichwertig“. Mit unter zehn aktiven Wochen wird p = 1 gesetzt (konservativ, aber Power fehlt). Vier-Wochen-Blöcke ohne erneute Platzvergabe im Bootstrap unterschätzen die Streuung der Vergabe.
- **Nicht von mir geprüft:** Zufallspfade, Marktdatenimport und die Reproduktion der Zahlen.
