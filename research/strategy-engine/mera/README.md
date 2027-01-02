# Marktphasen, Risiko und Evidenz im Forschungsbericht

[Top 10](Top10.md) · [Vorabplan #3963](https://github.com/Achi1984/meridian/issues/3963) · [Protokoll #3946](https://github.com/Achi1984/meridian/issues/3946)

**02.01.2027** · Versuch 1. Zehn verbundene Körbe, zwei Gewichtungen, jeweils zwei Kostenpfade über drei Jahrgänge. 90 Auswertungszeilen und 120 simulierte Jahrespfade aus 63 gemeinsamen Bewertungswochen. Kein unabhängiger Markttest, keine Kapitalzuweisung. Die letzten 21 der ersten 47 vollen Montag–Sonntag-Wochen jedes Jahres bilden das Testfenster. Zwischen den Jahren wird kein Kapital fortgeschrieben. Ein positives Fenster belegt keine positive Jahresrendite.

## Zuordnung der 90 Positionen

Jede Nummer bezeichnet mit dem Präfix ME, RA oder EV eine eigene Ergebniszeile in [ME.csv](ME.csv), [RA.csv](RA.csv) oder [EV.csv](EV.csv). ALGO meint ALGO 120. Die Namen ME01–30 beziehen sich nur auf diese Analyse und sind vom bestehenden Paper-Projekt ME1 getrennt.

| Korb | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| TTF135 | 01 | 11 | 21 |
| ALGO | 02 | 12 | 22 |
| WLD | 03 | 13 | 23 |
| RE134 | 04 | 14 | 24 |
| TTF135 + ALGO | 05 | 15 | 25 |
| TTF135 + WLD | 06 | 16 | 26 |
| TTF135 + RE134 | 07 | 17 | 27 |
| ALGO + WLD | 08 | 18 | 28 |
| ALGO + RE134 | 09 | 19 | 29 |
| WLD + RE134 | 10 | 20 | 30 |

**ME** ordnet die Beiträge des festen Korbs dem letzten abgeschlossenen Sonntag zu. BTCUSDT Spot über dem einfachen 200-Tage-Schnitt ergibt „oben“, sonst „unten“. Ein höherer Schnitt als vor 28 Tagen ergibt „+“, sonst „−“. Pro Phase stehen Anzahl und arithmetischer Mittelwert in USDT je Woche bei Basis und Stress. Leere Felder bedeuten keine Beobachtung. Die Rangliste verwendet keine Phase. Der Schlusskurs kann zum Wechsel noch nicht handelbar sein.

**RA** vergleicht jede Woche feste Gleichgewichte mit einem einzigen dynamischen Ansatz. Die 26 vorangegangenen Basiswochen bestimmen die invers zur Stichprobenvolatilität normierten Gewichte. Bei nicht positivem Mittel bleibt der Anteil in Cash. Bei Nullvolatilität bleibt der betroffene Anteil in Cash und das zweite Bein erhält höchstens die Hälfte. Bei zwei variablen Reihen folgt Division durch 1 + positiven Teil der Pearson-Korrelation. Kein Hebel, keine Zinsen. Dieselben Plangewichte gelten im Stress. Drift, Gebühren und Vermögen entwickeln sich je Pfad getrennt. Netto in USDT, Drawdown positiv in Prozent ab dem Hoch der Wochenendwerte einschließlich Startkapital. Exposure ist der zeitliche Mittelwert der investierten Zielquote.

Die 1.000 USDT sind eine Recheneinheit. Kosten in den Reihen aus [#3944](https://github.com/Achi1984/meridian/pull/3944) bleiben enthalten. TTF135 7/21 bp, ALGO und WLD 11/33 bp plus Funding, RE134 10/25 bp zusätzlich. Umschichtung nochmals 7/21 bp je Umsatz einschließlich Startkauf und Endverkauf. Zielbestand ist Gewicht × Vermögen nach Gebühr. Der Abzug ergibt sich iterativ aus der absoluten Differenz zu alten Beständen. Kein pauschales Dreifaches aller Kosten. TTF135 verwendet Sonntagsschlüsse, die beiden Krypto-Journale realisierte Ausstiege und RE134 versetzte Bewertungen. [#3962](https://github.com/Achi1984/meridian/pull/3962) zeigt Altbestand und Buchungsgrenzen. Fehlende Intrawochenverluste, offene Positionen und Handelbarkeit bleiben Grenzen der Interpretation.

**EV** prüft unter Stress die Summe der Wochenbeiträge, zusätzlich dieselbe Rechnung ohne die drei höchsten Beiträge je Jahr ohne Wiederanlage oder neue Belegung. Sieben chronologische Dreierblöcke pro Jahr ergeben 128 Vorzeichenkombinationen. p60 ist der Anteil mit Summe mindestens so hoch wie beobachtet (Toleranz 1e-10), mal 60, höchstens 1. Die Symmetrie und Unabhängigkeit der Blockvorzeichen sind unbewiesen. Die Korrektur umfasst die 60 Vergleiche dieser Studie. Frühere Auswahlversuche sind nicht vollständig erfasst. Selbst der kleinstmögliche Wert erlaubt keine statistische Bestätigung bei 5 %. Keine Rückoptimierung oder neue Handelsvariante.

## Berichte und Fortschreibung

Die Chat-Berichte um 08 und 20 Uhr Wien verwenden die jüngste geprüfte Fassung aus #3946 mit Stichtag, Stresswerten, historischem Rangvergleich und Ausschlussgründen. Alle zehn vergleichbaren Kandidaten stehen in der Tabelle. Eine abweichende Grundgesamtheit oder ein neues Messfenster braucht vorab einen eigenen Plan. Die sechs laufenden Stränge bleiben einzeln sichtbar. Neue Daten getrennt und prüfbar ergänzen. Unveränderte Daten ergeben keine neue Rangbewegung.

Nächster sinnvoller Kontrollversuch ist ein Vergleich mit gleicher investierter Quote auf unbenutzten Daten. Bei 45,9 % mittlerer Quote kann schon die Liquiditätsreserve den kleineren Drawdown erklären.

## Reproduktion mit Python 3.12

Im Modulordner mit Python-Standardbibliothek ausführen. Tests und Bericht benötigen nur die eingecheckten Daten.

```sh
python3 -m unittest -v
python3 study.py
git diff --exit-code -- ME.csv RA.csv EV.csv Top10.md
```

Der Neubau verwendet die drei CSV-Dateien aus [#3944](https://github.com/Achi1984/meridian/tree/6d0c4cea003fab960472739abaca878771a01d57/research/ttf330) und die 37 monatlichen Binance-ZIPs November 2023 bis November 2026 aus [#3958](https://github.com/Achi1984/meridian/pull/3958). [Archiv](https://data.binance.vision/?prefix=data/spot/monthly/klines/BTCUSDT/1m/) und [Prüfsummen](sources.sha256). Der 24.03.2023 liegt außerhalb dieses Fensters. NS01 bleibt gesperrt. Quellen lokal in input/ bzw. cache/ bereitstellen. Die Prüfung kontrolliert jede Minute vor Entnahme des Tagesabschlusses.

```sh
set -eu
mkdir -p input
for f in market330.csv nav.csv re134.csv
do
  git show "6d0c4cea003fab960472739abaca878771a01d57:research/ttf330/$f" > "input/$f"
done
python3 prepare.py input cache | cmp - panel.csv
python3 reference.py input | cmp - check.csv
```

Die separate Dezimalrechnung löst die Umschichtung über Kauf- und Verkaufsvorzeichen. 120 von 120 Paaren aus Netto und Drawdown stimmen bis 1e-9 überein. Alle 63 Phasen wurden zusätzlich mit einer gleitenden Zeitreihe gegengeprüft. 14 lokale Tests, zweiter Lauf bytegleich. Keine verworfene Variante. Eine fehlerhafte Darstellung des Tausenderpunkts wurde vor Veröffentlichung korrigiert.

## Gegenprüfung auf GitHub

- [Claude #3967](https://github.com/Achi1984/meridian/tree/5f6b3af24b6f0564f1594a2f686707c166549d3f/research/ra3963-claude) · 7 Tests. Die Spalte net enthält den Endwert einschließlich 1.000 USDT, weekly_dd einen negativen Bruchteil. Nach Umrechnung stimmen alle 60 festen Endwerte und alle 60 Drawdowns auf Quellpräzision überein.
- [Copilot #3966](https://github.com/Achi1984/meridian/tree/6ad3a8bf5122656e7b55f18e3eaa54fb55a854c3/research/ev3963-copilot) · 7 Tests. Alle 60 Blocktests und beide Rangfolgen stimmen mit der Bruchrechnung überein.

Für die Wiederholung die verlinkten Stände in separaten Arbeitskopien bereitstellen und `python3 crosscheck.py /pfad/ev3963-copilot/reference.py /pfad/ra3963-claude` ausführen. Die Prüfungen bestätigen Rechenwege auf gemeinsamen Daten.
