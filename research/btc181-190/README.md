# BTC181–190 · Was war vor den Ausbrüchen erkennbar?

Vorab #3667 auf #3665. Historische Forschung. Keine Übernahme der zusätzlichen Stärke-Regel. Sie senkt den Netto-PnL bei allen fünf Markt-Jahr-Vergleichen gegenüber dem BTC-Filter allein. Die neuen Märkte sind im BTC-Aufwärtstrend beide negativ.

| Markt Jan–Nov | BTC positiv | zusätzlich positive relative Stärke | direkt bei BTC positiv |
|---|---:|---:|---:|
| ALGO 2024 |181,62|37,16|23,76|
| ALGO 2025 |−6,05|−237,13|−230,49|
| ALGO 2026 |255,35|196,26|176,71|
| ADA 2026 |−34,85|−119,71|−123,92|
| XLM 2026 |−34,76|−48,72|−59,80|

Summierte USDT bei 1.000 Nominal je Einstieg, keine Wiederanlage. Unterschiedliche Zahl an Signalen und Kapitalbindung. Keine unabhängige Bestätigung. Das Modell unterstellt vollständige Ausführung beim Durchhandeln.

## Diagnose der beiden rückblickend ausgewählten Tage

ALGO 2026 im positiven BTC-Regime. Der Median des Vorabvolumens gegenüber den 96 vorherigen Viertelstunden war am 28. September 9,30-fach (6 Signale), am 8. Oktober 20,96-fach (2) und sonst 2,93-fach (54). Das mediane Residuum lag bei +1,56 %, +5,94 % und sonst +1,19 %. Der Rücklauf vom Hoch betrug 1,81 %, 0,90 % und sonst 1,06 %. Über alle übrigen Termine blieben 4,64 USDT. Das sind mehrere Signale an nur zwei ausgewählten Tagen. Kein Ableiten einer Volumenschwelle. Die beiden Tage stammen aus der QT480-Umsatzprüfung. Hier werden sie mit dem einheitlichen Kerzenmodell ausgewertet.

## Prüfschritte

- BTC181–183 nutzen die geprüften Archive von BTC180 sowie 82 weitere Archive. Dieselbe BTC20-Regel je Markt mit eigener 120-Minuten-Sperre. BTC-Zustand aus vorangehenden Tageseröffnungen. Tickannahmen in USDT für ADA 0,0001, XLM und ALGO 0,00001. Kauf eine Minute nach Signal, Limit 2 bp unter dem Open abgerundet, nur bei strikt tieferem Tief. Aktiver Verkauf 120 Minuten später, 2/7 bp und doppelte Kosten mit Funding. Der ALGO-Ausschluss wegen fehlenden Volumens vom 14.01.2025 bleibt bestehen.
- BTC184–186 schätzen Beta aus 96 gemeinsamen Viertelstundenrenditen vor der Signalstunde. Residuum ist die einfache Stundenrendite des Altcoins abzüglich Beta mal BTC-Stundenrendite. Das misst lineare relative Stärke, keine statistische Unabhängigkeit. Nur abgeschlossene Kerzen. Volumen und Rücklauf dienen der Diagnose.
- BTC187–190 berichten alle Termine, BTC positiv, positives Residuum, beide und die verbleibenden BTC-positiven Termine in summary.csv mit Stresskosten und ohne drei beste Beiträge. features.csv enthält die Tagesdiagnose. up26.csv versorgt das Portfolio. Copilot #3671 bestätigte alle 793 Residuen. Tests schützen Zeitgrenzen und replizieren BTC180.

## Reproduktion vom Branch

Python 3.11+, pandas, numpy und curl. Erster Lauf lädt öffentliche Archive und prüft Prüfsummen. Kein API-Schlüssel. Die ausführliche transfer.csv wird lokal erzeugt.

```sh
cd research/btc181-190
python transfer.py
python -m unittest
```

Optional mit resid_ref.py aus #3671 im Python-Pfad prüfen über `python -c 'from transfer import run; from resid_ref import residual; run(residual)'`.
