# M19.13–14 · Binance-Volumen und zeitlicher Vorlauf

Für jeden der drei Basiswerte ALGO, ETH und ENA stehen je 35.040 Viertelstunden von Binance Spot und Binance USD-M (USDT-Perpetual) zur Verfügung. 21.12.2025 00:00 bis 20.12.2026 23:45 UTC. Die 192 Archive stammen von [Binance Vision](https://data.binance.vision/), je Serie zwölf Monatsdateien (Dezember 2025 bis November 2026) und zwanzig Dezember-Tagesdateien. Zeitstempel im Spot-Archiv sind in Mikrosekunden angegeben, bei Futures in Millisekunden. Das Skript kontrolliert Öffnungszeit, Schlusszeit, Eindeutigkeit, Volumen und das lückenlose Zeitraster. Die 35.040 ALGO-Perpetual-Volumina stimmen mit dem Binance-Jahresausschnitt aus M19.08 überein.

Für die Übertragung wird das Basisvolumen gegen den Median der vorigen 96 abgeschlossenen Kerzen derselben Quelle gemessen. Damit sind konstante Skalierungsunterschiede unerheblich. Bei OKX dienen die jeweiligen Perpetual-Kontrakte zur Messung. Die Signalberechnung verwendet keine zukünftigen Volumina.

## M19.14

[Alle Richtungen](lead.csv) · [Prüfsummen](manifest.json)

Ein hoher Wert liegt bei mindestens 1,5-fachem Median vor. Die Spalten next_pct_high und next_pct_low zeigen den Anteil hoher Zielvolumina in der unmittelbar folgenden Viertelstunde, getrennt nach hohem bzw. niedrigem Quellvolumen in der abgeschlossenen Viertelstunde t. base_pct ist die gemeinsame Grundrate dieser beiden Gruppen. difference_pp ist ihre Differenz in Prozentpunkten. target_at_t trennt nach gleichzeitigem Zustand der Zielbörse (0 normal, 1 hoch, all beide). Je Richtung bleiben nach 96 Vorlaufkerzen und einem letzten offenen Folgewert 34.943 Beobachtungen. Die beiden Binance-Quellen heißen spot und perp.

Die Auswertung misst kurzfristige Volumenhäufungen. Sie kann weder eine handelbare Preisrichtung noch einen technischen Geschwindigkeitsvorteil nachweisen. Serienabhängigkeit, gemeinsame Marktimpulse und Tageszeit können das Ergebnis beeinflussen. Die Vergleiche sind rein deskriptiv.

## Reproduktion

Vor 2027 Wiener Zeit mit Python 3.12 und curl aus diesem Ordner. lead.py setzt die drei OKX-Dateien ALGO.json, ETH.json und ENA.json im gleichen Arbeitsverzeichnis wie die erzeugten Volumenreihen voraus.

```sh
python download.py /tmp/m192
python check.py /tmp/m192
python lead.py /tmp/m192
python -B -m unittest -q
```

## Ergebnisse

Alle 192 SHA-256-Werte stimmen mit den zugehörigen Binance-CHECKSUM-Dateien überein. Bei bisher normalem Zielvolumen zeigen alle 18 Richtungen höhere Folgequoten nach einem Volumenschub an der Quelle. Der Abstand liegt zwischen 7,81 und 18,11 Prozentpunkten. Für die beiden Perpetual-Märkte ergibt sich folgendes Bild.

| Coin | Binance hoch → OKX hoch in 15 min | Binance normal → OKX hoch | Differenz | Umgekehrte Differenz OKX → Binance |
|---|---:|---:|---:|---:|
| ALGO | 29,07 % | 18,55 % | +10,51 Pp. | +9,69 Pp. |
| ETH | 33,94 % | 15,83 % | +18,11 Pp. | +17,42 Pp. |
| ENA | 31,96 % | 16,11 % | +15,85 Pp. | +11,77 Pp. |

Für ETH werden nach 1.161 isolierten Binance-Impulsen 394 hohe OKX-Folgekerzen beobachtet. In Gegenrichtung waren es 384 von 1.168. Das beidseitige Muster spricht für einen gemeinsamen Aktivitätsindikator. Ob die Unterschiede zwischen beiden Richtungen stabil sind, ist offen.
