# WT301–330 · Methode und Reproduktion

[Prüfplan #3914](https://github.com/Achi1984/meridian/issues/3914) liegt zeitlich vor dem Download. Die Untersuchung übernimmt den WT180-Einstieg und WT120-Ausstieg. Es gibt keine Auswahl zwischen neuen Handelsregeln. Die neuen Merkmale dienen nur der Diagnose.

## WT301–310 · Kaskadenstärke

SOL, AVAX und LINK gegen USDT auf Binance USD-M. Gemeinsames Zeitfenster vom 2. bis einschließlich 22. Mai 2026 UTC, zugeordnet nach Kaskadenkerze. Das ist eine Ergänzung der WT-Stichprobe. Der 1. Mai ist nur Vorlauf. Der restliche Mai erlaubt spätere Ausstiege. Das ist ein historischer Test. Daten aus anderen Meridian-Studien können zeitlich überlappen. Gemeinsame Marktbewegungen und derselbe BTC-Filter verhindern die Interpretation als drei unabhängige Experimente.

- Quelle der stündlichen Liquidationsmeldungen ist [CryptoHFTData](https://www.cryptohftdata.com/exchanges/binance). Hash vor Dekompression. Nur Meldungen mit positivem gefülltem Volumen, überprüftem Symbol und passender Empfangsstunde. Handel und Empfang müssen in derselben UTC-Viertelstunde liegen.
- Eine eindeutige Kaskadenrichtung verlangt mindestens drei verschiedene Handelssekunden derselben Seite in weniger als 60 Sekunden innerhalb eines Balkens. Erfüllen beide Seiten diese Bedingung, entfällt der Balken. Für die Stärke werden pro Kaskadenbalken alle gemeldeten Füllungen dieser Seite mit Durchschnittspreis mal ausgeführter Menge summiert und durch den gesamten USDT-Umsatz des Balkens geteilt. Die Sekunden werden nur für den Auslöser dedupliziert.
- Die Börse begrenzt den öffentlichen Liquidationsstream. Stärke ist ein Anteil auf Basis sichtbarer Meldungen. Vollständigkeit einzelner Stunden lässt sich aus einem vorhandenen Archiv nicht ableiten. Es gibt keine Hochrechnung auf verdeckte Zwangsorders.
- H1 verwendet Spearman mit mittleren Rängen bei Bindungen auf bekannten WT180-Kandidaten vor Positionsbelegung. Zielgröße ist der einzelne Nettobeitrag relativ zum Konto bei 7 bp je Seite. Eine konstante oder zu kurze Reihe bleibt undefiniert.

## WT311–320 · Kauf- und Verkaufsdruck

Für Richtung d (+1 Kauf, −1 Verkauf) ist der gerichtete Druck d × (2 × Taker-Kaufmenge / Gesamtmenge − 1). Mengen in Basiseinheiten, je Balken normalisiert. Die Kaskade liegt im Balken k. OI muss von der Beobachtung an k bis k+1 fallen. Der BTC-Schluss an k+1 liegt über dem Schluss an k−95, auch bei Short. Es gilt positiver Anfangsdruck. Im Folgeintervall unterscheiden wir fortgesetzten Druck über null von Erschöpfung bei null oder darunter. Erschöpfung schließt einen Richtungswechsel ein.

H2 vergleicht den arithmetischen Mittelwert der einzelnen Nettobeiträge in Basispunkten, fortgesetzt minus erschöpft. all_pressure enthält alle beobachteten Kandidaten dieser Diagnose. base_pressure beschränkt zusätzlich auf fallenden gerichteten Druck, wie es WT180 verlangt. In n und bp steht fortgesetzt zuerst. Auch wenn der Druck positiv bleibt, kann er abnehmen. Nur die echte WT180-Teilmenge ist für die Kontorechnung zugelassen.

## WT321–330 · Transfer und Unsicherheit

Identische Bedingungen auf allen drei Märkten. Einstieg am Open k+2. Je Markt 150 USDT, zwei Drittel Nominal relativ zum aktuellen Kontowert, Stop 1,5 %, Ziel 2,5 %. Bei ungünstigem Gap gilt das Open, bei günstigem maximal das Ziel. Bei unklarer Reihenfolge zuerst der Stop. Funding mit Vorzeichen nach Einstieg bis einschließlich Ausstieg. Additive Kosten auf beide Umsätze mit 7, 14 und 21 bp je Seite. Der letzte Kostenfall extrapoliert die lineare Gebührenkomponente von WT120. Ein Konto je Markt, keine kombinierte Allokation. Keine Annahme über reale Orderbuchtiefe.

Fehlende Stunden bleiben unbekannt. Für jeden Viertelstundenplatz mit erfülltem Marktfilter ist bei passender Richtung ein zusätzliches Signal möglich. Bei positivem Anfangsdruck kann nur eine Richtung infrage kommen. Die Rechnung führt beide Fälle mit und ohne das Signal fort. Eintritt bis einschließlich der Ausstiegskerze blockiert. Bei gleichem Belegungsende und positiven Faktoren reichen je Kennzahl die beiden Extremwerte. Die Grenzen sind keine Konfidenzintervalle. Einzelne Extremwerte müssen nicht gemeinsam erreichbar sein.

Die beiden Hypothesen verwenden ausschließlich beobachtete Meldungen. Für jede werden 21 weitere Rechnungen mit jeweils einem ausgelassenen Signaltag erstellt. Strikt positive Werte auf allen Märkten und in allen Auslassungen sind das vorab gesetzte Mindestkriterium. Überlappende Haltedauern, gemeinsame BTC-Phasen, mehrere Diagnosen und die kurze Zeitspanne erlauben keinen Signifikanznachweis. Die Tagesauslassung trennt nach Signalzeit, nicht nach vollständigem Haltezeitraum.

Als zusätzliche Fehlerabschätzung begrenzt base_gap_delta die Druckdifferenz innerhalb der WT180-Signale bei unbekannten Stunden. Für jede mögliche Anzahl zusätzlicher Kandidaten ergeben die jeweils kleinsten und größten Werte die extremen Gruppenmittel. Diese Diagnose ändert das Prüfkriterium nicht. Für die Korrelation fehlt bei unbekannten Kaskaden der Stärkegrad.

## Nachrechnung

Im vollständigen Projekt unter research/wt330 mit Python 3.11 oder neuer ohne Optimierungsflag

```sh
python -m unittest discover
python verify330.py
```

Der zweite Befehl überprüft aus ledger.csv die Gruppen, Kontogrenzen, Tagesauslassungen und Referenzrechnungen. Jede Zeile ist eine Möglichkeit vor Belegung, kein ausgeführter Handel. k und last sind 15-Minuten-Indizes ab 1. Mai 00 Uhr UTC. optional kennzeichnet fehlende Stunden. r, z und triple sind Bruchteile des Kontowerts.

Für eine separate Rohdatenreproduktion in einer Arbeitskopie mit Netz unter Beachtung der Abrufgrenzen

```sh
python -m pip install pyarrow==22.0.0 zstandard==0.25.0
for coin in SOL AVAX LINK
do
  python fetch330.py "$coin" context
  python fetch330.py "$coin" archive
  python retry330.py "$coin"
done
python check_retry.py
python study330.py
python verify330.py --raw
```

Archivstände können sich ändern. Hashes in hours.csv und sources.json vergleichen. Beim ersten Versuch fehlte im Liquidationsdateinamen USDT, dadurch gab es nur HTTP 404. Diese Versuche wurden vollständig verworfen. Der korrigierte Abruf verwendete dieselben Daten und Zeitgrenzen. Binance-Kurs-, OI- und Funding-Dateien werden mit den veröffentlichten SHA-256-Werten geprüft.
