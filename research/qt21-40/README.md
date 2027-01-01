# QT21–40 · Woher kommt der Renditeabstand?

01.01.2027 · [Vorabregeln #3476](https://github.com/Achi1984/meridian/issues/3476) · Basis [QT02–20 #3474](https://github.com/Achi1984/meridian/pull/3474)

**Entscheidung** · RE134 bleibt erster Prüfkandidat. Beide unveränderten Ausführungen weiter getrennt betrachten. Die zusätzliche Steuerung kostet in jedem Szenario Rendite und mindert die schwersten Verluste nur im jüngeren Zeitraum. Für ALGO 120 fehlen zeitgleiche Ausführungsbelege. Bei MT ist die Finanzierung offen. Die drei Konten lassen sich derzeit nicht belastbar zu einem Portfolio zusammenrechnen.

## QT21–25 · Modell, Kapitalbindung, Kosten, Vollanlage und Abgleich

[Alle Beiträge](sources.csv) in logarithmischen Prozentpunkten über den gesamten Zeitraum. TS61 enthält bereits interne Modellkosten. Modell bezeichnet die Änderung der Modellkurve ohne äußere Kosten. Die für die Kursbewegung verfügbaren Stücke stammen vom Vortag. Der jeweilige Wert vor Gebühren ergibt sich aus dem letzten Endvermögen plus diesen Stücken mal Kursänderung. Die Summe der logarithmischen Bruttoänderungen abzüglich des Modellbeitrags ergibt den Effekt der Marktbeteiligung. Die Summe der Logarithmen von Endvermögen geteilt durch Vermögen vor Gebühren ergibt den äußeren Kosteneffekt. Beide Effekte zusammen mit dem Modellbeitrag ergeben die Nettoänderung. Die Vollanlage kauft einmal und verkauft am Ende. Die Differenz zur Vollanlage berücksichtigt deren Gebühren ebenfalls.

| RE134, 01.05.2020 bis 30.11.2026, Basisfall mit einer Sitzung Verzögerung | Log-Prozentpunkte |
|---|---:|
| Modellkurve | +64,83 |
| Geänderte Marktbeteiligung | −20,12 |
| Äußere Kosten QT01 | −0,67 |
| QT01 gesamt | +44,03 |
| Äußere Kosten Vollanlage | −0,20 |
| Abstand QT01 zur Vollanlage | −20,59 |

Rundungsdifferenzen sind möglich. Von 1.000 USD bleiben modelliert 1.553,25 USD dynamisch und 1.908,39 USD voll investiert. Die Aufteilung erklärt die zusätzliche Steuerung. Eine Zuordnung der internen Modellrendite zu einzelnen Wertpapieren ist aus den beiden aggregierten Kurven nicht möglich. Kein neues Signal, keine Auswahl nach Ergebnis. Die acht Fälle teilen Daten aus zwei Zeiträumen ab Mai 2015 bzw. Mai 2020 mit je zwei internen Verzögerungen und 10 bzw. 25 Basispunkten je äußerem Umsatz.

## QT26–30 · Gemeinsame Extremtage und MT

[Schlechteste Handelstage](tails.csv) · Nach Erstkauf je Modell die schlechtesten 5 % aller Tagesintervalle, aufgerundet und bei Gleichstand früherer Tag zuerst. Im jüngeren Basisfall überschneiden sich 58 von 83 Tagen dynamisch und 49 von 83 bei Vollanlage. An den schwächsten RE81-Tagen verliert RE134 im Mittel 0,69 % dynamisch bzw. 1,06 % voll. Jede Variante hat eigene Extremtage. Die Überschneidung misst gemeinsame Belastung, keine unabhängig bestätigte Diversifikation.

[MT zum 01.01.2027 um 03:46 UTC](evidence.json) · Die absoluten Gewichte der neun Märkte summieren sich auf 30,96 % des Modellkapitals. Netto sind es −27,58 %. Von der Bruttoexposition entfallen 48,06 % auf Gold, Silber und Öl, 30,59 % auf Krypto und 21,35 % auf ETFs. Das sind Gewichte, keine Risikobeiträge. Für 15 Kalendertagspaare und neun Märkte liegen 0 von 135 Finanzierungseinträgen vor. Die bereinigte Rendite und die Korrelation zu RE134 bleiben offen.

## QT31–35 · ALGO 120

[Ausführungsdaten](evidence.json) · Neun geschlossene Papertrades, +68,42 USDT bis 10:00 UTC. Zwischen modelliertem Zeitpunkt und Protokoll liegen beim Einstieg im Median 26,93 Minuten, beim Ausstieg 26,98 Minuten. Beim ersten Open einer vollen Minute nach Beobachtung sind sechs von neun Einstiegen ungünstiger. Median über alle Einstiege +29,09 Basispunkte, schlechtester Wert +188,58. Beim Ausstieg sind drei von neun ungünstiger, Median −13,91. Die getrennten Mediane sind keine realisierte Slippage.

Bei 870 späteren SA26-Orderbüchern wurde dieselbe ganze Kontraktzahl für Kauf und Verkauf aus dem besten Briefkurs für rund 1.000 USDT bestimmt. Ein Kontrakt entspricht zehn ALGO. Die sichtbare Tiefe reichte in allen 870 Fällen. Median des besten Spreads 0,91 Basispunkte. Kosten eines sofortigen Hin- und Rückhandels über mehrere Preisstufen im Median 6,37 und maximal 15,27 Basispunkte vor Gebühren und Finanzierung. Diese Momentaufnahmen liegen nach den neun Trades. Kein Paar belegt deren Ausführung.

Von fünf separat geprüften TS81-Proben kam eine innerhalb der vorgesehenen Minute an. Keine enthielt ein Signal. Die beiden jüngsten verfügbaren Stichproben aus der begrenzten GitHub-Laufliste vor dem Auftrag sind keine lückenlose Zeitreihe. [Auszüge mit ZIP-Prüfsummen](samples.json) aus den Läufen 53123230273, 53124468633 und dem Paperstand 53124240987. Die ursprünglichen Konto- und Marktdaten wurden nur gelesen.

## QT36–39 · Verlustphasen und unabhängige Fortschreibung

[Alle 32 Pfade](stress.csv) · Rückgang vom bisherigen Höchststand inkl. Startkapital. Bei Gleichstand frühestes Tief, davor letzter Höchststand, danach erste Rückkehr zum Hoch. Leere Erholung bedeutet zum Ende noch offen. Die 63-Tage-Fenster überlappen und beginnen nach Erstkauf.

| RE134 im jüngeren Basisfall | Dynamisch | Vollanlage |
|---|---:|---:|
| Größter Rückgang | 7,59 % | 8,87 % |
| Tiefpunkt | 28.12.2022 | 28.12.2022 |
| Erholung auf das Hoch vom 03.09.2021 | 01.06.2023 | 02.06.2023 |
| Schwächste 63 Sitzungen | −3,61 % | −6,84 % |
| Negative Fenster von 1.591 | 425 | 402 |

Die schlechtesten Fenster liegen zu unterschiedlichen Zeiten. Im frühen Basisfall betrug der maximale Rückgang dynamisch 6,04 % gegenüber 5,75 % bei Vollanlage. Dauer und Schwere fallen nicht immer gemeinsam günstiger aus.

Für zwei echte QT01-Modelljournale mit gleichem Kalender, Stichtag und Kostensatz ist die Prüfung vorbereitet. Die Registrierung akzeptiert ausschließlich den Stand am festgelegten Stichtag. Den ausgegebenen Wert vor neuen Daten separat mit Zeitnachweis im Forschungsprotokoll hinterlegen. Die Prüfung kontrolliert denselben historischen Inhalt durch erneutes Abspielen und vergleicht nur spätere Ergebnisse. Ein lokal berechneter Prüfwert allein belegt keinen Zeitpunkt. Die Prüfung kann keine manipulierten Originalkurse erkennen, wenn sie schon bei der Registrierung vorlagen. Es liegen keine registrierten neuen Modelljournale vor.

```sh
export PYTHONPATH=../qt01:../qt02-20:../sa01-20:../sa21-40:../sa41-60
python freeze40.py RE134.sqlite RE81.sqlite --register
python freeze40.py RE134.sqlite RE81.sqlite --verify "$PREVIOUS_DIGEST"
```

## QT40 · Reproduktion

Im vollständigen Klon in diesem Ordner mit Python 3.11+, NumPy und pandas. Die historischen Git-Objekte müssen verfügbar sein. Die Skripte schreiben ausschließlich lokale Forschungsdateien.

```sh
sh run.sh --from-clone
# Wiederholung mit lokal vorhandenen Eingaben
sh run.sh
```

Sieben lokale Tests. Die optionale Gegenrechnung benötigt die zwei getrennten Referenzordner. Claude [Lauf 53125514365](https://github.com/Achi1984/meridian/actions/runs/53125514365), Artefakt 18395986814, Patch auftrag.patch, SHA256 des Archivs 3e8f3e7f7c51b5aac64de56cd94d7e1cd489a3deab3dbab3ef739e717eb2d355. Copilot [#3479](https://github.com/Achi1984/meridian/pull/3479) Stand 5a23be9122cc646f287e61e96b3da36db9e1fed7. Beide Referenzen wurden getrennt getestet. 32 Verlustepisoden und 16 Extremtagvergleiche stimmen überein. Artefakte können ablaufen.

```sh
PYTHONPATH=../qt01:../qt02-20:../sa01-20:../sa21-40:../sa41-60:../qt40-claude:../qt40-copilot python references.py
```
