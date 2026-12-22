# V12.181–185 · Historischer Vergleich (#2241)

BTC, ETH, SOL auf Binance USD-M. Bekannter Zeitraum 01.12.2025–30.11.2026
und separat 01.–20.12.2026 UTC. Der Dezember überschneidet sich mit früheren
Studien, daher kein unangetasteter Test. Je 1.000 USDT, drei gleiche Anteile,
25 % je Anteil ohne Wiederanlage. Keine Kontoanbindung.

181 nutzt die bestätigten V177-Ausbrüche invers. Je Markt belegt ein Signal
16 volle Viertelstunden, auch bei Ablehnung oder Stopp. Kein Einstieg im
unvollständigen Restfenster. Taker zum Open gegen Limit am vorigen Close für
eine Kerze. Gleiches oder kreuzendes Open sperrt das Limit. Durchhandel
erforderlich, Stopp 1,5 % auch in der Füllkerze, Kurslücken berücksichtigt.
OHLC-Näherung ohne Queue, Latenz, Teilfüllungen oder Post-only-Nachweis.
Kostenmodell in Basispunkten je Seite: Maker 2, Taker 5+3 Slippage, Ausstieg
immer Taker. Keine bestätigte Kontogebühr. Historisches Funding an folgenden
Kerzenöffnungen. Dezember setzt durchgehend achtstündige Abrechnung voraus.
Fehlt das Monatsarchiv (404), erscheinen nur Ausführungszahlen. Nach
Veröffentlichung kann der Lauf manuell wiederholt werden.

182 verlangt eine mediane 24h-Kerzenspanne von mindestens 20 bp als
Kostenpuffer. 183 folgt ab ±2 % Tagesbewegung dem Trend, sonst invers.
184 verlangt 60 % Taker-Volumen in Ausbruchsrichtung. Jeweils separat ab 181.
185 prüft zusätzlich Durchhandel um mehr als 2 bp, doppelte Handelskosten
und Ausschluss der drei größten Nettogewinner bei identischen Mengen.
Brutto-bp je Zeitfenster zählen ausgelassene Signale mit null.
Dezember: ab 100 Maker-Fills verwerfen, wenn netto nicht positiv oder
Bruttonachteil gegenüber Taker mindestens 6 bp je Signal. Kein automatischer Start.
