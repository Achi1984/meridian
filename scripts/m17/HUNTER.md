# M17.06–07 · BTC und ETH auf vier Stunden

[Vorabplan #2531](https://github.com/Achi1984/meridian/issues/2531) auf #2530.
Nur historischer Suchlauf mit bekannten Kursen. Kein Zeitplan, keine Order,
keine Verbindung zur Gewinnerliste oder zu produktiven Bots. Das Programm
erzeugt bei jedem Aufruf alle Regelbeschreibungen, Ablehnungen und Vorschläge
aus einer festen Bibliothek. Es erfindet keine zusätzlichen Varianten.

## Wiederholung

Python 3.11+, Standardbibliothek, aus scripts/m17. Ziel muss neu sein.
Der Lauf wertet nur 2020–2023 UTC aus. Das bestehende komprimierte Archiv
wird als Ganzes auf seine Prüfsumme geprüft und entpackt. Spätere Kurse
sind aus der Suche ausgeschlossen. 2027 ist im Archiv nicht enthalten.

    python -m unittest -q
    python factory.py /tmp/meridian-2531
    diff research2531/trials.csv /tmp/meridian-2531/trials.csv
    diff research2531/proposals.json /tmp/meridian-2531/proposals.json
    sha256sum /tmp/meridian-2531/ledger.csv
    cat research2531/ledger.sha256

Das Handelsjournal mit 1.362 Zeilen wird lokal erzeugt. Git enthält seine
Prüfsumme. Die Zeilen gehören zu zehn getrennten Versuchen und dürfen
nicht zu einem Portfolio summiert werden. trials.csv enthält Regel, Quelle,
Stichprobe, Kosten, Kennzahlen und Ablehnungsgründe. proposals.json enthält
nur Forschungsvorschläge, Datenlücken und eine leere Gewinnerliste.

## Ausführung und Grenzen

Je Symbol 8.766 aufeinanderfolgende Kerzen. Am 18.12.2022 um 12 UTC haben
beide Märkte Nullvolumen. Diese Kerze bleibt sichtbar, keine nachträgliche
Auswahl anhand späterer Liquidität. Kein gebuchter Fall berührt die Kerze
im Prüfbereich. Die 24h-Veränderung vergleicht Schluss i mit Schluss i−6.
Volumen ist das Quotevolumen der letzten abgeschlossenen Kerze, verglichen
mit den 42 vorherigen Kerzen. Wochenendtag zum Schluss der Signalkerze.
Eintritt am Open i+2, eine volle Kerze nach Signal. Ausstieg spätestens i+8.
Der Stopp greift erst am beobachteten Open, Kurslücken können größere Verluste
auslösen. Zeitgleicher Ausstieg vor Neueinstieg. Kein Intrabar-Stopp.
Überschneidungen sind nur innerhalb einer Regel gesperrt.

Preisreihe als ungehebeltes Spotmodell interpretiert. Keine Behauptung
tatsächlicher Spot-Fills. Keine Fundingreihe vorhanden. Pro Seite 7 bp
Gebühren und 3 bp Slippage als Annahme. Netto je Trade = Kursverhältnis − 1
− 0,001 × (1 + Kursverhältnis). Stress verdoppelt den Kostensatz.
Alle Renditen in den Dateien sind Dezimalbrüche. Summen gleich gewichteter
Einzelrenditen sind keine verzinsten Kontorenditen.

## Ergebnis

Einziger Forschungsvorschlag ist ETH surge (119 Fälle). Mittleres Netto
+0,5102 %, doppelte Kosten +0,3095 %, ohne die fünf besten Trades
+9,5621 Prozentpunkte in Summe über 114 Fälle. Positiv 2020–22, negativ 2023.
Der unbedingte Vergleich mit derselben Stopplogik ergibt +0,0521 % je
Startpunkt (8.716 teils überlappende Beobachtungen). Zeitgleiches Halten
für 24h ohne Stopp ergibt +0,8304 % je ausgewähltem Einstieg. Dieser
Vergleich erlaubt Überschneidungen und ist keine handelbare Portfoliokurve.

Zusatzdiagnose nach der Auswahl: Doppelte Kosten und Entfernung der fünf
besten Stress-Trades zusammen ergeben −13,2703 Prozentpunkte, rund −0,1164 %
je verbleibendem Trade. Kein Beleg für einen robusten Vorteil. Keine Anpassung
an dieses Ergebnis. Die unabhängige Gegenrechnung prüft Anzahl, Netto und
Stress für alle Regeln. Unberührte Fenster, statistische Korrektur und
versionsgleiche Paper-Ausführungen fehlen. Keine künstliche Zuweisung
stündlicher Phasen aus 4h-Daten. Keine Handelsfreigabe.
