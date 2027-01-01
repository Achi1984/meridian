# QT02–QT20 · Wann lohnt sich die zusätzliche Risikosteuerung?

01.01.2027 · Vorabprotokoll [#3470](https://github.com/Achi1984/meridian/issues/3470) auf QT01 [#3469](https://github.com/Achi1984/meridian/pull/3469). Ausschließlich Forschung. Keine Parametersuche. Zwei bekannte Zeitfenster, zwei Kostenannahmen und zwei interne Verzögerungen liefern acht verbundene Vergleiche. Renditen beziehen sich auf Modellvermögen und berücksichtigen die hinterlegten Kosten. Die tatsächliche Ausführbarkeit der einzelnen Positionen bleibt offen.

**Entscheidung** · RE134 mit und ohne zusätzliche Risikosteuerung getrennt weiter beobachten. Die Vollanlage erzielt in acht von acht Fällen mehr Rendite. Im frühen Zeitraum hat sie sogar in allen vier Fällen den kleineren maximalen Rückgang. Im jüngeren Zeitraum reduziert die dynamische Quote das Risiko, kostet aber deutlich Rendite. Die Warnung bleibt eine Anzeige. ALGO 120 und MT erhalten keine Kapitalzuweisung aus dieser Studie.

## QT02–04 · Daten, Zeitbezug und Marktphasen

Aus TS61 stammen die Modellkurven ab Januar 2015 bzw. 2020. Verglichen wird nach der Aufwärmphase vom 01.05.2015 bis 31.12.2019 und vom 01.05.2020 bis 30.11.2026. QT01 berechnet zum Monatsende aus 63 Renditen das Gewicht für den nächsten Schlusskurs. Ziel sind 5 % jährliche Schwankung, maximal 100 % Einsatz. Die Verzögerungen 1 und 2 betreffen das Ausgangsmodell.

SA46 klassifiziert jede Tagesrendite anhand des Vortages von RE81. Der Trend ist der 63-Tage-Ertrag. Hohe Schwankung bedeutet, dass die 20-Tage-Volatilität über dem bis dahin bekannten historischen Median liegt. In [phase.csv](phase.csv) stehen additive logarithmische Prozentpunkte ohne Erstkauf. Im jüngeren Basisfall bei einer Sitzung Verzögerung erzielt RE134 gegenüber RE81 in ruhigen Aufwärtstrends +6,65 Punkte. Die übrigen drei Phasen ergeben zusammen −2,22 Punkte. Diese Abhängigkeit rechtfertigt keinen nachträglichen Phasenfilter.

## QT05–08 · Gemeinsame Verluste und Kombination

[pair.csv](pair.csv) vergleicht beide risikogesteuerten Reihen nach Einstieg. Im jüngeren Basisfall fallen sie an 679 von 1.653 Tagen gemeinsam. Die Korrelation beträgt 0,911. Aus jeweils 500 USD ohne spätere Umschichtung entsteht eine Mischung mit etwas kleinerem Rückgang in sieben der acht Fälle gegenüber RE134. Die Mischung verdient in allen acht weniger als RE134. ALGO und MT fehlen zeitlich vergleichbare, bestätigte Daten für ein gemeinsames Konto.

## QT09–12 · Dynamische Quote, Vollanlage, Kosten und Risiko

[portfolio.csv](portfolio.csv) enthält alle 40 Läufe. Je 1.000 USD, Cash unverzinst, äußerer Umsatz inklusive Erstkauf und Schlussverkauf zu 10 bzw. 25 Basispunkten. Die Spalte fees_usd enthält nur diese Zusatzkosten. Die Modellkosten stecken bereits im Kurs. Der Rückgang startet bei 1.000 USD, die annualisierte Schwankung wie in QT01 nach dem Erstkauf. Vollanlage bedeutet 100 % in die jeweilige Modellkurve. RE134 behält dabei seine interne defensive Allokation.

| Jüngerer Basisfall, eine Sitzung Verzögerung | Endwert USD | Rendite p. a. | Maximaler Rückgang | Volatilität p. a. |
|---|---:|---:|---:|---:|
| RE134 voll | 1.908,39 | 10,32 % | 8,87 % | 8,14 % |
| RE134 dynamisch | 1.553,25 | 6,92 % | 7,59 % | 5,30 % |
| Beide dynamisch, anfangs je 50 % | 1.519,84 | 6,57 % | 7,15 % | 5,25 % |
| RE81 dynamisch | 1.486,44 | 6,21 % | 7,92 % | 5,43 % |
| RE81 voll | 2.787,06 | 16,85 % | 23,08 % | 15,38 % |

## QT13–15 · Warnzeitpunkt, Treffer und Erholung

[warning.csv](warning.csv) zählt Intervalle inklusive Einstiegskosten. Bei mindestens 5 % Verlust vom bisherigen Hoch wird erst das folgende Intervall markiert. Jeder markierte Tag zählt einzeln, auch während einer langen Verlustphase. Im jüngeren RE134-Basisfall waren 106 von 213 markierten Intervallen negativ und 107 positiv. Von insgesamt 740 negativen Intervallen wurden 634 verpasst. Die Trefferquote unter Warnung liegt bei 49,8 % gegenüber 44,7 % Verlustanteil insgesamt. Die Summe positiver Tagesänderungen ist kein simulierter Ausstiegsgewinn. Ein automatischer Verkauf lässt sich daraus nicht begründen.

## QT16–18 · ALGO 120 und MT

[evidence.json](evidence.json) enthält neun abgeschlossene ALGO-120-Papertrades aus der eingefrorenen TS51-Datei. Finanzierung bleibt unverändert. Bei 7 und 14 Basispunkten je Seite bleiben 68,42 und 55,76 USDT. Beide Reihen verzeichnen höchstens zwei Verluste in Folge. Die Rückgänge von 1,45 % und 1,73 % beziehen sich nur auf abgeschlossene Trades ab 1.000 USDT. Im Stressfall bleiben ohne die drei größten Gewinne 0,29 USDT. Die kleine Stichprobe und fehlende Zwischenstände begrenzen die Aussage.

MT zeigt im SA56-Stand vom 01.01.2027 um 03:46 UTC zwei rückwirkende Änderungen an früheren Tagen. Für 15 Kalenderintervalle und neun Märkte sind null von 135 Finanzierungseinträgen bestätigt. Kalenderintervalle belegen keine Handelssitzungen. Fehlende Zahlungen bleiben unbekannt.

## QT19 · 10.000 zufällige Vergleichspfade je Fall

[controls.csv](controls.csv) zeigt die Verteilung der Endwerte. Jeden Monat wählt eine faire Zufallsentscheidung eine der zwei bereits kostenbereinigten QT01-Monatsrenditen. PCG64 mit Seed 20270101 startet in jedem Fall neu, gleich lange Reihen teilen die Masken. Der erste Monat enthält die Kaufkosten, der letzte den Schlussverkauf. Zusätzliche Wechselkosten entfallen. Die Referenz ist dadurch idealisiert und kein ausführbares Portfolio. Im jüngeren Basisfall erreichen 2.253 von 10.000 Pfaden den RE134-Endwert oder mehr, unter Stress 3.605. Das ist kein p-Wert und keine Wahrscheinlichkeit eines realen Handelsvorteils.

## QT20 · Reproduktion und Vorwärtsprüfung

Aus diesem Ordner im vollständigen Git-Klon mit historischen Eingabeobjekten. Getestet mit NumPy 2.3.5 und pandas 2.2.3.

```sh
sh check.sh --from-clone
# Wiederholung mit lokal vorhandenen Eingaben
sh check.sh
```

Zehn Tests prüfen unter anderem die 16 QT01-Pfade, den Zeitbezug der Phasen, Kosten, Warnung, Kombination und Datenlücken. Optional mit beiden externen Referenzordnern ausführen.

```sh
PYTHONPATH=../qt01:../sa01-20:../sa41-60:../qt20-claude:../qt20-copilot python check_refs.py
```

Claude [Lauf 53124277112](https://github.com/Achi1984/meridian/actions/runs/53124277112), Artefakt 18394952870, SHA256 88ae594e8bab40e24b58ff63d33d8d80ce92a6356601b8c4ce888c2fd3e6b990. Die Referenz aus dem Patch in auftrag.patch rechnet mit Brüchen. Copilot [#3473](https://github.com/Achi1984/meridian/pull/3473), Stand 7ccc62919f94a5fa9cfd2b21f0f5f17c8be47efe. Alle 16 Warnpfade und beide ALGO-Kostenfälle stimmen überein. Das Claude-Artefakt kann ablaufen.

Für neue Daten zwei getrennte fortschreibbare QT01-Modelljournale mit Symbol RE134 und RE81, gleichem Kalender, Start, Kostensatz und vorab dokumentiertem Stichtag verwenden. Die Skripte laden keine Kurse herunter.

```sh
PYTHONPATH=../qt01:../sa01-20:../sa41-60 python forward20.py RE134.sqlite RE81.sqlite
```

Die Auswertung öffnet beide Journale schreibgeschützt und reproduziert ihre Einträge vor dem Vergleich. Ab dem Stichtag zählen nur spätere Renditen. Die Warnung verwendet ab dort ein neues Hoch, die Modellpositionen laufen weiter. Der 50/50-Vergleich normiert die bestehenden Reihen am Stichtag und unterstellt keine zusätzlichen Einstiegskosten. Ohne Folgeperiode bleibt die Rendite leer. Echte neue Modelljournale und ein unabhängiger Profitabilitätsnachweis stehen aus. Keine Aktivierung.
