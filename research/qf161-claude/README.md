# QF161–164 · Zeitfolge der Signalbücher (#3424)

Claude-Referenz mit synthetischen Zahleneingaben. Beim Abgleich auf QF111 korrigiert.

* Erste Anfrage strikt nach dem Modellempfang in derselben UTC-Minute.
* Börsenzeit strikt nach Modellempfang und spätestens bei lokaler Antwort. Antwort in derselben Minute, frühestens bei Anfrage.
* Widersprüchliche gleichzeitige Anfragen sperren. Identische Kopien zählen einmal. Die synthetische Eingabe setzt gleiche Startuhr bei Duplikaten voraus.
* Je Seite 20 streng sortierte Preisstufen mit positiven ganzen Kontraktzahlen. Kein Ersatz eines ungültigen ersten Buchs.

Lokal mit python3 -B -m unittest prüfen.
