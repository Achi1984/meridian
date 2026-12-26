# M19.79–88 · ALGO Paper

[Gemeinsame Kontoansicht und Journal](https://github.com/Achi1984/meridian/blob/paper-m199-algo/m199/ALGO.md) · [Reservierung](https://github.com/Achi1984/meridian/issues/2646) · [Börsendaten](FEEDS.md)

## Betrieb und Isolation

Drei voneinander unabhängige virtuelle Konten mit jeweils 1.000 USDT, ein Platz pro Konto, kein Hebel, keine Orders oder Börsenschlüssel. Der Zeitstempel im Journal zeigt den letzten verarbeiteten Abruf. Die Ausführung erfolgt getrennt vom bisherigen Dienst. Keine Änderung der bestehenden Zeitpläne. Nur runner.py, paper.py und feeds.py werden für den Betrieb gebraucht. Forschungsimporte und fremde Kontendateien bleiben außen vor.

1. Abgeschlossene OKX-15-Minuten-Kerze nach M19.29 mit Binance-Takeranteil Perpetual > 50 % und Spot ≤ 50 %. Alle Konten erhalten dasselbe Signal. Bei belegtem Platz protokolliert das Konto die Auslassung.
2. Einstieg ab Minute fünf bis vor Minute sechs nach Signal. Keine rückdatierten Fills. OKX ALGO-USDT-SWAP, ganzzahlige Kontrakte zu zehn ALGO. Einsatz inklusive Einstiegsgebühr maximal 1.000 USDT und höchstens verfügbares Guthaben. Modellierte 7 bp pro Seite zusätzlich zum tatsächlichen Spread und zur Ausführung über mehrere Preisstufen. Das ist konservativer als das reine Eröffnungsmodell. Keine Aussage über die individuelle Gebührenstufe. Funding anhand der abgerechneten Rate und des nächsten verfügbaren vorherigen Viertelstundenschlusses als Näherung für den Markpreis.
3. Control verkauft nach 240 Minuten ab Signal. OI verlängert bis 480 nur bei Schluss über eigenem Ausführungspreis und Schluss vor 30 Minuten sowie steigendem Binance-OI (−5 bis +235 Minuten). Adaptive verlängert unter denselben Bedingungen und verkauft nach 300, 360 oder 420 Minuten bei Schluss unter Einstieg oder höchstens auf Höhe des Schlusses vor 30 Minuten. Bei fehlendem OI keine Verlängerung. Bei verspäteter Beobachtung zählt der erreichbare Kurs. Kein Ersatz durch eine andere Börse.
4. Ein Lauf pro Viertelstunde angestrebt. Verzögerungen oder Ausfälle können zu verpassten Einstiegen und verspäteten Ausstiegen führen. Ohne frische Daten kein künstlicher Kurs. Wenn die Tiefe oder die Fundinghistorie für den Ausstieg nicht reicht, bleibt die Position bis zur nächsten gültigen Prüfung offen. In diesem Fall Warnung im Journal. Maximalalter des Buchs zehn Sekunden.
5. Einzelne Zustandsdatei mit lesbarer Übersicht und JSON. Vor jeder Aktualisierung wird die vorherige Fassung eingelesen. Schreibschutz gegen parallele Änderungen über die bisherige GitHub-Blob-ID. Bei Konflikt keine Überschreibung. Niemals aus einem Fehler heraus neu initialisieren. Der Stand ist realisiert, offene Positionen sind separat vermerkt.
6. Ab 31.12.2026 14:00 UTC keine neuen Einstiege (acht Stunden plus Reserve). Die Sperre gilt ab 31.12.2026 23:00 UTC, entsprechend Mitternacht in Wien. Kein Weiterrechnen 2027, auch bei offenen Positionen. Kein automatischer Neustart im Folgejahr.

## Abnahme

Vor Start die beiden unabhängigen Referenzen und lokale Daten aus M19.78 bereitstellen. Aufruf im Codeverzeichnis. Für den Kontenlauf die drei Betriebsdateien in ein leeres Verzeichnis kopieren. runner.py --init ausschließlich einmal nach erfolgreicher Prüfung. Bei Folgeaufrufen nur runner.py ohne Argument und mit dem aktuellen ALGO.md. Der Lauf kann bei einem Signal bis zur fünften Minute warten. Die Datei enthält ausschließlich Simulationsergebnisse und öffentliche Marktdaten.

```sh
export PYTHONPATH=/tmp/ref
python -B -m unittest -q
python -B -m unittest scripts.m199_reference.reference -q
(cd liquidations && python -B -m unittest -q)
(cd transfer && python -B -m unittest -q)
python -B runner.py --accept
```

[Claude #2647](https://github.com/Achi1984/meridian/issues/2647) prüft 369 historische Entscheidungen und eine separate Nettorechnung einschließlich Finanzierung. Die historischen Entscheidungen verwenden Modellpreise. Der Test belegt keine realen Fills. 26 lokale und 10 Referenztests. Copilot-Zuweisung #2648 abgelehnt (403), Persistenztests durch Codex. Simulierte Zustandswiederherstellung, Doppelsignal, fehlendes OI, Buchalter, Handelsgröße, Jahresgrenze und Finanzierung geprüft. Die Abnahme stellt keinen Profitabilitätsnachweis dar.

## Getrennte Diagnosen

[Liquidationen](liquidations/README.md) decken keine der 26 Verlängerungen ab. Keine zusätzliche Handelsbedingung. [Mehrjahresvergleich](transfer/README.md) über fünf andere Märkte. Alle fünf OI-Varianten fallen ohne die drei besten Abschlüsse ins Minus. Keine Aktivierung weiterer Märkte.
