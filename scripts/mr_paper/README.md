# MR07–10 · isolierte Paperkonten

Jedes Konto hält simulierte 1.000 USDT in einem eigenen Branch mr-paper-mr07
bis mr-paper-mr10. Der stündliche Lauf um Minute 12 UTC nutzt das jüngste
erfolgreiche mr-observe-Archiv von main. Pull Requests rechnen nur zur Probe.
Keine API-Schlüssel, privaten Handelsendpunkte oder Börsenorders.

* MR07 eröffnet am UTC-Tag D−7 einen Short für einen zuvor erfassten Termin.
  Ausstieg ab D 00:00 UTC. Kalenderereignisse sind Tagesprognosen.
* MR08 eröffnet ab D+1 einen Short. Der Termin muss vor D bekannt und in den
  letzten zwölf Stunden vor D erfasst worden sein. Ab D wird er eingefroren.
  Ausstieg ab D+8. Die Freigabe selbst ist nicht als ausgeführt bestätigt.
* MR09 verwendet dieselben Regeln und braucht bei Einstieg die Phase bear aus
  V12.126, höchstens 30 Stunden alt. Ein Phasenwechsel erzwingt keinen Ausstieg.
* MR10 wählt unter den Mitgliedern des relativ zu BTC stärksten positiven
  Sieben-Tage-Sektors den Titel mit den meisten Autoren und einem gültigen
  MR04-Signal. Unvollständige Stocktwits-Stichproben führen zu keinem Einstieg.
  Ausstieg sieben Tage nach Eröffnung.

Die Kalenderarme nutzen die OKX-Zuordnung aus MR03.2, ein Einstiegsfenster von
sechs Stunden und je Token und Tag höchstens einen Einstieg. Je Konto maximal
drei Positionen zu je 100 USDT ohne Hebel, höchstens eine je Symbol. Ab 15 %
Rückgang vom höchsten Nettostand keine neuen Einstiege. Bestehende Positionen
werden weiter bewertet. Mindestens 1 Mio. USDT geschätzter 24h-Umsatz und
höchstens 0,2 % Spread beim Einstieg. Marktpreis der ausführbaren Seite ohne
Tiefensimulation, dazu je Seite 5 bp angenommene Gebühren und 3 bp Slippage.
Funding auf festem Referenznominal, positiver Satz belastet Long. Netto enthält
die Ausstiegsreserve. Die Stressrechnung verdoppelt Gebühren und Slippage.

Ausstiege erfolgen zum ersten verfügbaren Kurs nach Fälligkeit. Zeitverzug,
Datenlücken und Terminänderungen können die Ergebnisse beeinflussen. Bei
fehlenden Kursen einer offenen Position bleibt der letzte Stand erhalten und
der jeweilige Job schlägt sichtbar fehl. Kein automatischer Kontoreset.
STOP im Kontobranch oder v12-data/output verhindert die Fortschreibung.

Tests aus dem Stammverzeichnis mit
`PYTHONPATH=scripts/mr_observe python3 -m unittest discover -s scripts/mr_paper`.

Kalenderkorrekturen werden nach Beobachtungszeit eingeordnet, auch bei Empfang
nach Mitternacht. Funding-Termine werden mit dem vorher beobachteten OKX-Intervall
(1, 2, 4, 6 oder 8 Stunden) abgeglichen. Nicht rekonstruierbare Änderungen oder
fehlende Zahlungen stoppen ausschließlich die betroffene Kontofortschreibung.
