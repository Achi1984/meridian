# MT-Marktvergleich (#2251): Grenzen der Auswertung und Kosten

Geprüfter Commit: `5255565d08a038fd6d535f65b42e13c0a274f123` (main). Geprüft nur durch Lesen des Codes. Es gab keine Marktabfragen, keine Läufe, keine Orders. Es wurden keine neuen Strategien untersucht.

Quellen: `scripts/backtest/mt_history.py` (historisch, kurz H) und `scripts/backtest/mtrend_forward.py` (vorwärts, kurz F). Zeilenangaben gelten für diesen Commit.

Kennzeichnung: **[belegt]** = im Code sichtbar. **[Annahme]** = nicht am Code oder an Daten geprüft.

## Ablauf in Kürze

- Universum (F:14): BTC, ETH, SOL, GC=F, SI=F, CL=F, SPY, QQQ, EWY. Alle Preise kommen von Yahoo, täglich, mit `auto_adjust=True` (H:21, F:121).
- Signal (F:134–153): Vorzeichen von drei Lookbacks (90/180/365 Tage), Volatilitätsziel über 60 Beobachtungen, Deckel je Markt 0,5 und Brutto 2,0.
- Rechnung: wöchentliche Neugewichtung, Kosten pauschal 12 bp je Einheit Umschlag (F:113, H:58, F:169).

## Prüfliste

### 1. Tägliche Bruttobeiträge ≠ Portfolio-Netto
- **Befund:** Die Beiträge je Markt (`CONTRIB`) werden vor Kosten und als einfache Summe in % ermittelt. Die Portfolio-Kurve ist netto der Umschlagskosten und wird verkettet.
- **Beleg:** H:44–54 (`parts`, `CONTRIB[key][m] += v * 100`) gegenüber H:54, H:58 (`eq *= …`).
- **Auswirkung:** Die Summe der Beiträge ist nicht `ret_pct`. Ein Markt-Beitrag sagt nichts über den Anteil am Netto-Ergebnis. Zinseszins und Kosten fehlen. Der Wert gilt nur als Diagnose, wie im Code vermerkt (H:46).
- **Fehlt:** Gegenrechnung Σ Beiträge gegen verkettetes Brutto, dann Brutto gegen Netto. Läuft nicht in F, dort gibt es keine Beiträge je Markt.

### 2. Kosten: nur Umschlag, einheitlich 12 bp
- **Befund:** Kosten fallen nur bei der wöchentlichen Neugewichtung an, pauschal für alle Märkte. Die Gewichte bleiben zwischen den Terminen konstant, es gibt kein Driften. Die implizite tägliche Neugewichtung ist kostenlos.
- **Beleg:** `COST` F:113. Anwendung H:58, F:168–171. Tagesrendite mit festem `w` H:44/54, F:163–164.
- **Auswirkung:** Kosten sind eher zu niedrig angesetzt, je nach Markt (Krypto-Spread, Futures-Spread, Slippage in Stressphasen). `cost_mult=2.0` (H:82) prüft nur die Skalierung, keine marktabhängige Struktur.
- **Fehlt:** [Annahme] Ob 12 bp je Markt realistisch sind. Keine Quelle im Code. Kein Test mit marktspezifischen Kosten.

### 3. Krypto-Funding
- **Befund:** Krypto wird mit Spot-Kursen (`BTC-USD` usw.) gerechnet. Ein Short ist nur eine negative Gewichtung. Funding, Basis und Leihkosten gibt es nicht.
- **Beleg:** F:14, F:163. Keine Funding-Daten im Pfad.
- **Auswirkung:** Longs und Shorts auf Perps hätten Funding bezahlt oder erhalten. Das Vorzeichen hängt vom Marktumfeld ab. Die Wirkung ist unbekannt und kann bei Shorts in Bullenphasen das Ergebnis verbessern oder verschlechtern.
- **Fehlt:** Funding-Historie und Rechnung. Die Hinweise in STATUS.md zu Funding betreffen andere Strategien, nicht diese Auswertung.

### 4. Rohstoff-Rollkosten (GC=F, SI=F, CL=F)
- **Befund:** Die Futures kommen als Yahoo-Fortlaufreihe. Die Rollmechanik wird nicht modelliert.
- **Beleg:** F:14, F:121. Es gibt keinen Roll-Code.
- **Auswirkung:** [Annahme] Sprünge beim Kontraktwechsel erscheinen als Rendite. Reale Roll-Rendite oder -Kosten (Contango/Backwardation) fehlen oder sind verzerrt. Die Richtung des Fehlers ist offen und je Markt verschieden. `auto_adjust` ändert an Futures [Annahme] nichts.
- **Zusatz [Annahme]:** Rohöl hatte im April 2020 negative Kurse. Der Schutz `px.at[prev, m] > 0` (H:45, F:163) verwirft zwar Folgetage mit negativem Vortag, nicht aber den Tag davor. Ob die Yahoo-Reihe das enthält und was der Code damit tut, ist nicht geprüft.
- **Fehlt:** Prüfung der Reihen auf Sprünge um Rolltermine und den April 2020. Vergleich gegen Einzelkontrakte.

### 5. ETF-Ausschüttungen (SPY, QQQ, EWY)
- **Befund:** Mit `auto_adjust=True` sind Dividenden rückwirkend in die Kurse eingerechnet (Gesamtrendite). Das gilt für Long und für Short mit umgekehrtem Vorzeichen.
- **Beleg:** H:21, F:121.
- **Auswirkung:** Ein Long erhält Ausschüttungen korrekt, ein Short zahlt sie symmetrisch. Das passt nur, wenn realisierte Konten Ausschüttungen ebenfalls erhalten oder zahlen. Das ist bei Paper/CFD [Annahme] nicht gesichert. Quellensteuer, Leihgebühr und Kostenquote fehlen. Die Kostenquote steckt im Kurs.
- **Beachten (F):** Weil die Reihe bei jedem Lauf neu geladen wird (F:3 „stateless“), ändern sich frühere Werte rückwirkend, wenn Yahoo neu anpasst. Der Vorwärtstest ist daher nicht unveränderlich.
- **Fehlt:** Vergleich Kurs- gegen Gesamtrendite. Ein Nachweis, ob das Zielkonto Ausschüttungen abbildet.

### 6. Finanzierung und Hebel
- **Befund:** Brutto kann bis 2,0 gehen. Zinsen auf Kredit, Zinsen auf Cash und Sollzinsen für Shorts fehlen.
- **Beleg:** `GROSS_MAX` F:113 und F:150–152. Kein Zins-Term in H:54 oder F:164.
- **Auswirkung:** Bei Brutto 2,0 sind Finanzierungskosten relevant. Der Sharpe-Wert enthält weder die Cash-Rendite noch sie als Abzug. Er ist daher kein Überrendite-Sharpe.
- **Fehlt:** Zinsreihe und tatsächlich genutzte Bruttoquote im Zeitverlauf. Der Code gibt die Bruttoquote nicht aus.

### 7. ETF gegenüber Einzelaktie
- **Befund:** Das Universum enthält keine Einzelaktien.
- **Beleg:** F:14.
- **Auswirkung:** Aussagen gelten nur für diese neun Indizes, Rohstoffe und Coins. Für Einzelaktien fehlen Splits, Delisting, Gaps, Leihbarkeit von Shorts und Ausschüttungsrisiko. Das ETF-Ergebnis darf nicht auf Einzelaktien übertragen werden.
- **Fehlt:** Eigener Test, falls Einzelaktien je gewollt sind. Nicht Teil dieses Auftrags.

### 8. Historisch gegenüber vorwärts
- **Befund:** H nutzt `target_weights` unverändert (H:57), aber mit anderem Fenster und Datenschnitt. Der Vorwärtstest beginnt am 16.12.2026 (F:110) und hat zum Zeitpunkt der Prüfung nur wenige Tage. Sharpe gibt es erst nach mehr als 20 Tagen (F:175).
- **Auswirkung:** Das Kriterium (H:83: Rendite > 0 und Sharpe ≥ 0,5 je Teilzeitraum) kann historisch geprüft werden. Vorwärts gibt es bis zum Termin am 16.06.2027 keine belastbare Aussage. Beide Rechnungen verwenden die gleichen Kosten- und Datenlücken (Punkte 2–6).
- **Fehlt:** Gleiche Datenversion in H und F, Ablage der Rohdaten je Lauf.

### 9. Universum und Datenhistorie
- **Befund:** Die Simulation startet am 01.06.2015 (H:14). Ein Markt bekommt Gewicht 0, solange er weniger als 300 Beobachtungen hat (F:139).
- **Beleg:** H:14, F:139–141.
- **Auswirkung:** [Annahme] SOL (Yahoo erst ab etwa 2020) und teils ETH fehlen in den frühen Jahren, also läuft der Anfang auf kleinerem Universum mit anderem Risikoprofil. Das Universum wurde im Nachhinein gewählt (SOL, EWY). Das ist Auswahlverzerrung. Mit den Teilzeiträumen T1/T2 (H:78–81) ist das nicht kontrollierbar.
- **Fehlt:** Ausgabe der aktiven Märkte je Jahr. Prüfung der ersten Datenpunkte je Ticker.

### 10. Zeit und Sharpe
- **Befund:** Die Kurve ist eine Kalendertagsreihe mit vorgetragenen Kursen (`ffill`, F:131). Sharpe wird mit √365 annualisiert (H:71, F:175).
- **Auswirkung:** An Wochenenden und Feiertagen haben Nicht-Krypto-Märkte Rendite 0. Das senkt die Streuung und verändert Sharpe gegenüber einer Handelstagsrechnung. Die Neugewichtung läuft am ersten Kalendertag der ISO-Woche (H:55–59, F:165–172). An einem Feiertag handelt sie zu einem vorgetragenen Kurs. Schlusskurse der Märkte stammen von unterschiedlichen Uhrzeiten (Krypto 00:00 UTC, ETFs US-Schluss) [Annahme].
- **Beleg Zeitbezug (kein Vorlauf):** Gewichte werden mit Daten bis zum Tag `d` berechnet (`raw.loc[:day]`, F:135) und wirken erst auf die Rendite des Folgetags (Rendite wird vor der Neugewichtung gerechnet, H:41–59). Ein direkter Look-ahead ist im Code nicht erkennbar.
- **Fehlt:** Sharpe auf Handelstagen. Test mit Verzögerung um einen Tag.

### 11. Robustheit der Kriterien
- **Befund:** T1 und T2 teilen sich den Schnittpunkt (`<= cut`, `>= cut`, H:81). T2 umfasst nur 30 % der Tage.
- **Auswirkung:** Zwei Zeiträume, ein fester Schwellenwert Sharpe 0,5. Das ist keine Aussage über Streuung. Ein Konfidenzintervall oder Blockbootstrap gibt es nicht.
- **Fehlt:** Streuung des Sharpe-Werts. Der Unterschied zwischen Parameterwahl und Zufall bleibt offen.

## Offene Annahmen (Zusammenfassung)

1. 12 bp je Markt (Punkt 2).
2. Futures-Rollverhalten und Ölpreis April 2020 in der Yahoo-Reihe (Punkt 4).
3. Ausschüttungen beim Zielkonto (Punkt 5).
4. Datenstart von SOL und ETH (Punkt 9).
5. Uhrzeiten der Schlusskurse (Punkt 10).

## Ergebnis

Die Auswertung zeigt eine Kursreihe vor Funding, Rollkosten, Finanzierung und Leihgebühr. Sie taugt als Plausibilitätsprüfung der Trendregel. Für einen Vergleich der Netto-Aussichten am echten Konto reicht sie nicht. Der Vorwärtstest ist wegen der rückwirkenden Yahoo-Anpassung nicht reproduzierbar, solange keine Rohdaten abgelegt werden.
