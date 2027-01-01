# M20 · Gemeinsame Offline-Prüfung

[Vorabplan #2925](https://github.com/Achi1984/meridian/issues/2925). Keine Aktivierung. Historische Daten bis 30.11.2026 UTC. Betriebsdiagnose Dezember separat. Ab 01.01.2027 Wien gesperrt. Keine Parametersuche.

## M20.01–10

|Nr.|Ergebnis und Grenze|
|---|---|
|01|19 Quellen des Sammlers scripts/m13/inventory aus main 7c1b2280 plus vier zusätzliche MR-Dashboards zur Identitätsprüfung. Alle vier MR-Konten sind im Sammelbericht enthalten. 65 eindeutige Einträge inklusive älterer Konten, Schattenreihen und Beobachtungen. Keine Aussage über die Vollständigkeit externer Dienste. Private Exporte bleiben außerhalb des Repos.|
|02|In #2663, ccb5129d, execution.minutes führt jede der neun fehlenden bestätigten Minuten zu KeyError. Alle neun Ausfälle einzeln reproduziert. Das erklärt einen möglichen Mechanismus, die damaligen Rohantworten fehlen. audit.reference prüft im Offline-Entwurf ein 60-Zeilen-Fenster und wiederholt bei fehlenden Minuten einmal innerhalb des Slots. Danach explizite Lücke, keine Ersetzung. Keine Änderung des laufenden Beobachters.|
|03|Stand 27.12.2026 08:55 UTC. 58 Einträge höchstens 24 Stunden alt, sieben ältere Grid- und Teststände. 24 h ist eine Altersklasse, kein Nachweis der individuellen Sollfrequenz.|
|04|audit.inventory sortiert nur innerhalb von Gruppe und Währung nach Nettoprozent. Ungleiche Laufzeiten und Kostenabdeckung bleiben sichtbar.|
|05|Netto = Brutto + vorzeichenbehaftetes Funding abzüglich Kosten auf gesamten Umsatz. Keine Nachbelastung bereits bereinigter PnL. Copilot #2928 Stand 401d8495. 54 endliche Kostenfälle stimmen überein.|
|06|Offene Derivate über ausführbare Gegenkurse inkl. Ausstiegsreserve bewerten. Claude #2927, Lauf 52084303736. Gegenrechnung auf acht realisierten Kurven stimmt überein. Offene historische Positionen nicht rekonstruierbar.|
|07/08|audit.compare verlangt gleiche Börse, Instrument, Signalzeit, Richtung und vorab empfangenes Buch bis zehn Sekunden alt. Im Beobachtungsfenster 52 Slots, 50 Tiefenmessungen, 48 Kerzensätze, zwei Kerzenfehler, null Signalereignisse. Daher kein gemessener Slippage-Vorteil. Funktion synthetisch geprüft.|
|09|163 verschiedene Pfade in #2924 #2917 #2916 #2911 #2898 #2829 #2783 #2663 #2541 #2928 geprüft. Nur STATUS.md überschneidet sich (#2541 und #2663). Keine automatische Schließung. RE134 ist Referenz, RE141 benötigt belegbare Verzinsung, WS bleibt bis zu längeren Nettoreihen offen. GB18 als Rangregel zurückgestellt.|
|10|SHA256SUMS fixiert diese Dateien. portfolio.HASH fixiert die historischen Eingaben. Private, veränderliche Betriebsdaten sind vom reproduzierbaren Forschungsstand getrennt.|

## Weitere Module

- [11–20 Marktphasen](regime.md) · Reale Kontrollrechnung nach Abschluss, Marktphasen mangels verknüpfter Kursdaten unbekannt.
- [21–30 Kapitalaufteilung](portfolio.md) · Halbierte Konten in zwei Zeiträumen. 10.000 USDT nur lineare Sensitivität. Gemeinsame Tagesbewertungen und Wechselkurse fehlen.
- [31–40 Signale](signals.md) · GB-Originalergebnisse übernommen. Weitere Regeln sind getestete Funktionen ohne historischen Wirksamkeitsnachweis.

## Wiederholung

Python 3.11 mit IANA-Zeitzonen. DATA ist der Ordner scripts/m19100 aus Commit 79f79776782610a80e74b5300d5ad0e0cfb3dfdc (#2783), nur die vier flows-Dateien aus portfolio.md. Im Verzeichnis research/m20 ausführen.

```sh
sha256sum -c SHA256SUMS
python -m unittest discover
python crosscheck.py "$DATA"
python portfolio.py "$DATA" | diff -u replay.txt -
python regime.py "$DATA" | diff -u regime_control.csv -
```

Betriebsinventar separat aus einem lokalen M13-Export erzeugen. Argumente für audit.py sind Eingabe-CSV, neuer privater Ausgabepfad und Zeitpunkt in UTC-Millisekunden. Keine aktuellen Daten nach dem Sperrtermin beschaffen.
