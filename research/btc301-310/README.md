# BTC301–310 · Richtung, Stärke und Beschleunigung

Vorab #3898 auf #3875. Auswertung der unveränderten ALGO-Long- und XRP-Short-Signale. Die Merkmale dienen der Diagnose und lösen keine Aufträge aus.

## BTC301–304 · Historie

Die 71 SHA-256-geprüften BTC-Monatsarchive enthalten Tagesopens von Januar 2021 bis November 2026. QT700 vergleicht jeweils Januar bis November. Einstiegspreise im Feld opening sind Minutenopens des Altcoins zur Limitbildung. Für BTC werden nur 21 Opens strikt vor dem Signal genutzt. Der Einstieg folgt eine Minute später. Abgleich des Stichtags und der 20-Tage-Rendite mit BTC300.

## BTC305–308 · Vorab definierte Messung

sigma ist die Stichprobenstandardabweichung der letzten 20 täglichen BTC-Logrenditen. score ist die 20-Tage-Logrendite geteilt durch sigma mal Wurzel aus 20, mit Vorzeichen der Position. Betrag unter eins gilt als seitwärts. Ab eins in Handelsrichtung gilt trend, in Gegenrichtung opposed. acceleration ist die Differenz zwischen der jüngsten und der vorherigen Zehntages-Logrendite, wieder in Handelsrichtung. Beschleunigung und Trend werden separat untersucht. Keine Grenzwertsuche.

## BTC309–310 · Reproduktion

22 von 41 ALGO- und 41 von 85 XRP-Signalen liegen in der Seitwärtsgruppe. Kein starker Gegentrend unter den bereits durch BTC gefilterten Signalen. Das ist keine Aussage über ungefilterte Märkte. Alle 126 Wertepaare für Richtung und Beschleunigung sowie die Volatilität stimmen mit Copilot #3902 bei 01c72587ec9a148e536ea2f5c6055a94620a6e14 bis auf 1e-10 überein.

Python 3.12, pandas 2.2.3, numpy 2.3.5 und curl im Verzeichnis research/btc301-310.

    python trend310.py
    python -m unittest
    git diff --exit-code -- pins.txt trend.csv

Optional mit trend_ref.py aus #3902 im PYTHONPATH.

    python -c "from trend310 import run; from trend_ref import trend; run(trend)"
