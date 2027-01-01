# Meridian · GT01–20, LF01–20 und PF01–10

**Keine Freigabe.** Die zeitversetzte Altcoin-Reaktion deckt die angenommenen Kosten nicht. Im historischen Modell liegt eine feste Quote vor beiden Kelly-Verfahren. BTC-Abwärtsphasen belasteten die Trendregel auch bei Shorts. Die 50 Prüfungen teilen sich bekannte Daten und sind keine unabhängigen Handelsideen.

- [Festlegung](PLAN.md) und [LF01–20](LF.md) mit [Einzelfenstern](windows.csv)
- [GT01–20](GT.md) mit unveränderten Guide20-Einstiegen
- [PF01–10](PF.md) und [Kontoprotokoll](pf_samples.csv)

## Quellen und Gegenprüfungen

[Hauptlauf](https://github.com/Achi1984/meridian/actions/runs/53177601871) und [Nachlauf](https://github.com/Achi1984/meridian/actions/runs/53178011113) mit identischen Zeitfenstern. HTTP 503 erforderte Wiederholungen. Im Ergebnis sind alle 35 Originalarchive enthalten und kein Ersatzwert. [BTC140](https://github.com/Achi1984/meridian/blob/8fa89d7f089d6015eecd219cfe94f317951fb550/research/btc131-140/events.csv) lieferte den unabhängigen Richtungsabgleich für alle 840 Stunden. In BTC140 ist die Seite als Gegenrichtung definiert.

[Copilot](https://github.com/Achi1984/meridian/blob/ec98a80b72c655d73c4e61cc5bccb92973cb63ee/research/guide50-copilot/lag_ref.py) bestätigt 14.269 Verzögerungsentscheidungen bei gültigen Preisen. [Claude](https://github.com/Achi1984/meridian/blob/dc1e1b6cde741755ac111266f776df986ae47e9b/research/guide50-claude/kelly_ref.py) bestätigt die 124 Gewichte der separaten Momentenformel. Diese Prüfung umfasst weder das ursprüngliche QT341-Kelly noch die gesamte Ausführung. Alle Auswertungen sind historisch, ohne Livekurse, Kontoänderungen oder Orderzugriff.

## Reproduktion mit Python 3.12

Im Ordner zunächst die lokalen Tests und die zwei direkt wiederholbaren Auswertungen ausführen.

```sh
python3 -m unittest -v test_gt50 test_lf50 test_pf50
python3 days50.py
python3 pf50.py
```

Für den vollständigen Abgleich die oben verlinkten Referenzdateien als lag_ref.py und kelly_ref.py in eine Arbeitskopie legen. Tardis und Binance Vision müssen erreichbar sein. Keine API-Schlüssel. Die Liquidationsdateien werden gegen pins.txt geprüft. hashes.json hält je Monat die BTC-Stundenquelle und je Tag zuerst die BTC-Metriken und dann die 20 Preisarchive in MARKETS-Reihenfolge fest. Bei Änderungen der Daten die Abweichung vor einer Neubewertung protokollieren.

```sh
for i in 0 1 2 3 4 5 6 7
do
  python3 source50.py "$i" > "unit$i" || exit 1
done
python3 lf50.py unit[0-7]
python3 cross50.py unit[0-7]
python3 gt50.py btc.csv
```

Der einmalige Datenabruf ist aus dem PR entfernt. Änderungen sind auf diesen Forschungsordner beschränkt.