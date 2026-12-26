# M19.72–75 · Zeitpunkte der offenen Kontrakte

Für die 123 [ALGO-Signale](../m197/signals.csv) liegen 738 Messpunkte vor. Überlappungen ergeben 731 eindeutige Zeitstempel. Sie stammen aus 118 anhand der mitgelieferten SHA-256-Prüfsummen geprüften Binance-Tagesarchiven der ALGOUSDT-Perpetuals. Gegenüber M19.64 kamen sieben UTC-Tage hinzu. Die Änderung über vier Stunden stimmt bei allen 123 Signalen exakt mit M19.64 überein.

Die Rohreihe verwendet die Kontraktmenge aus dem Feld sum_open_interest. Für die Entscheidungen ab Signalbeginn sowie nach 120, 240, 300, 360 und 420 Minuten dient jeweils der fünf Minuten ältere Messwert. Dieser Puffer ist eine Modellannahme. Die tatsächliche Empfangszeit ist unbekannt. Für die Verlängerung nach vier Stunden sind ausschließlich die ersten drei Werte verfügbar. Die nachfolgenden Stundenwerte dürfen frühestens an ihrem jeweiligen Entscheidungszeitpunkt einfließen. Die Kontraktmenge allein weist weder die Handelsrichtung noch gedeckte Shortpositionen nach.

Zur Reproduktion aus diesem Ordner vor 2027 in Wien ausführen. Der erste Aufruf ergänzt fehlende Tage im Cache unter /tmp/m194ctx. Die Funktion series liest die Archive anschließend offline und bricht bei fehlenden Werten ab.

```sh
python -B oi8.py
python -B -m unittest test_oi8 -q
```
