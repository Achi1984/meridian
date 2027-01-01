# SA41–60 · 1. Jänner 2027

[Vorabplan #3458](https://github.com/Achi1984/meridian/issues/3458) auf [#3456](https://github.com/Achi1984/meridian/pull/3456). RE134 ist stark von ruhigen Aufwärtsphasen abhängig. Bei ALGO 120 fehlen zeitgleiche Ausführungsbelege. Der aktuelle MT-Abruf wiederholt den vorigen Stand. Keine neue Strategie, kein Parameterwechsel, keine Eingriffe in iOS, Paperbots oder M19.183.

## SA41–45 · Auswahlfehler im Register

[Prüfergebnis](inv41.json). SA41 gleicht 316 Zeilen mit 314 IDs ab. Zwei BTC-Kontrollen wurden doppelt geführt. SA42 findet 92 exakte Quellenbezeichnungen, 274 IDs teilen sich 52 davon. Ein gemeinsamer Dateiname belegt keine identische Strategie. Acht von neun abgeleiteten ALGO-Einstiegen sind bei 120 und 240 gemeinsam. Eine projektweite Zahl unabhängiger Versuche oder eine korrigierte Zufallswahrscheinlichkeit ist daraus nicht bestimmbar.

SA43 zählt nur verwertbare Zeilen mit Abschlüssen und Nettoangabe. Bei 186 IDs und einem Median von fünf Abschlüssen liegen 136 im Minus und 50 im Plus. 39 der 50 positiven IDs haben weniger als zehn Abschlüsse. Die IDs umfassen Kontrollen und Schattenrechnungen. Geldbeträge unterschiedlicher Konten werden nicht addiert.

SA44 prüft, welche der 50 positiven Ergebnisse nach Herausnahme der drei größten Gewinne positiv bleiben.

| Einordnung | IDs |
|---|---:|
| Höchstens drei Abschlüsse, keine Reststichprobe | 19 |
| Fehlende Top-3-Angabe | 5 |
| Verbleibende Abschlüsse ohne positiven Saldo | 24 |
| Verbleibende Abschlüsse mit positivem Saldo | 2 |

Die zwei positiven Fälle sind ALGO 120 und OKX Fib 15m. Der früher ausgewiesene Wert 43 für nichtpositive Reste enthält 19 leere Stichproben. Auch bei den 26 auswertbaren Resten ist dies nur eine Konzentrationsdiagnose. Insbesondere Trendfolge kann von wenigen großen Gewinnen abhängen.

SA45 prüft die Zeitstempel gegen die Festlegung aus #3451 am 01.01. um 09:07:50 UTC. Der jüngste datierte Registerwert stammt vom 30.12. um 22:35:08 UTC, 19 IDs haben keine Zeitangabe. Keine Bestätigung auf frischen Daten im Register. Die hier verwendeten alten Werte sind keine aktuelle Kontenrangliste.

## SA46–50 · RE134 gegen RE81 bei unverändertem Risikoziel

SA46 verwendet die acht bekannten Vergleiche mit 5 % Zielvolatilität. SA47 klassifiziert jeden Handelstag ausschließlich mit Daten bis zum vorherigen Schluss. Maßstab ist die unskalierte RE81-Modellkurve aus dem jeweiligen Fall. Positiver Trend bedeutet eine 63-Tage-Rendite über null. Erhöhte Schwankung bedeutet eine Stichprobenstandardabweichung der letzten 20 Tagesrenditen über dem Median aller davor verfügbaren 20er-Werte. Die Phase kann zwischen Kosten- und Verzögerungsfällen leicht abweichen.

SA48 vergleicht mittlere tägliche Nettorenditen in Basispunkten, SA49 summiert relative logarithmische Renditen unter separater Berücksichtigung der Startkosten. SA50 nimmt für beide Depots jeweils dieselben Phasentage heraus und verkettet die übrigen Tagesfaktoren unverändert. Ohne Neuberechnung der Positionen ist das eine Diagnose der Abhängigkeit und keine umsetzbare Handelsregel.

| Vorherige Phase | RE134 mit höherem Tagesmittel | RE134 mit höherem Endwert ohne diese Phase |
|---|---:|---:|
| Positiv, normale oder geringe Schwankung | 8/8 | 2/8 |
| Positiv, erhöhte Schwankung | 3/8 | 8/8 |
| Nicht positiv, normale oder geringe Schwankung | 4/8 | 8/8 |
| Nicht positiv, erhöhte Schwankung | 0/8 | 8/8 |

[Phasentabelle](phases.csv) und [Endwerte](phase_summary.csv). Im jüngeren Basisfall mit erster Verzögerung von Mai 2020 bis November 2026 sind 881 von 1.653 Intervallen ruhige Aufwärtsphasen. Der Unterschied pro 1.000 USD Startwert verändert sich ohne diese Intervalle von +66,81 auf −25,65 USD. Das Entfernen betrifft mehr als die Hälfte der Intervalle. Die vier jüngeren Fälle fallen alle zurück. In turbulenten Phasen mit nichtpositiver Trendrendite liegt RE134 um 0,37 bis 2,06 Basispunkte pro Tag hinter RE81. Die früher festgestellten geringeren Gesamtverluste bei anderen Risikobudgets garantieren hier keinen zusätzlichen Schutz. Zwei bekannte Zeitfenster und vier technische Ausprägungen je Fenster liefern keine acht unabhängigen Bestätigungen. Die Daten enden vor der Auswahl.

## SA51–55 · Vorwärtsprüfung ALGO 120

[Quellen](sources51.json) und [Ergebnis](result51.json). SA51 vergleicht den fixierten Kontostand e8090a7 vom 01.01. bis 09:15 UTC mit dem früheren Stand bis 08:45. Beide enthalten neun Abschlüsse und +68,42 USDT Modellnetto. Die zwei Laufarchive haben leere Ereignislisten und denselben Endstand. SA52 beginnt mit der ersten ganzen Minute nach #3451. Für 09:08 bis 09:15 UTC exklusiv liefern die vorliegenden TS81-Stichproben keine zeitgleichen Minuten. TS81 ist eine Stichprobe, keine minütliche Pflichtquelle. Dies belegt keinen Ausfall des Bots. Die laufende QF71-Sammlung 53118485296 hatte beim Abruf noch kein fertiges Archiv.

SA53 trennt geplante Termine von tatsächlichen Anfragen. SA54 prüft ganze Kontrakte zum Modellnominal von 1.000 USDT über beide Seiten. Die Probe zum Termin 09:15 kam erst 182,757 Sekunden später. Die Probe um 09:30 kam nach 0,558 Sekunden. Beide Bücher decken die jeweilige Modellgröße, aber nur die zweite Antwort liegt innerhalb von 60 Sekunden ab Solltermin. Die gleichzeitigen Buchdifferenzen betragen 5,05 bzw. 3,67 bp vor Gebühren. Beide Proben liegen nach der ausgewerteten Kontogrenze und enthalten kein Signal. SA55 meldet keinen neuen Abschluss, keine bestätigte Ausführung und keinen berechenbaren Ausführungsgewinn. Alte Daten werden nicht mit späteren Buchpreisen ergänzt.

## SA56–58 · MT

[Prüftabelle](mt56.json). SA56 findet im neueren Git-Stand 7eb4154 denselben Bericht vom 01.01. 03:46 UTC. Er zählt einmal. Drei unterschiedliche Stände zeigen vier Revisionen, darunter zwei Vortage. SA57 findet 16 abgelaufene Kalendertage ohne Lücke, aber ohne vollständige Bestätigung der einzelnen Marktschlüsse. Der laufende 1. Jänner ist separat. SA58 prüft 15 Intervalle für neun Märkte. Für keine der 135 Kombinationen ist eine explizite Finanzierung oder bestätigte Nullbuchung enthalten. Das sind Prüffelder, keine 135 fälligen Zahlungen. Die historische Nettokorrektur bleibt offen.

## SA59–60 · Gegenrechnung und Entscheidung

[Claude #3459](https://github.com/Achi1984/meridian/issues/3459), Lauf 53119577655, Artefakt 18393094762. Acht Tests und 11.468 übereinstimmende Phasenzuordnungen nach Aufwärmung. Die eigenständige Depotberechnung aus SA21 bestätigt mit diesen Phasen alle 32 Endwertpaare nach Weglassen. [Copilot #3461](https://github.com/Achi1984/meridian/pull/3461), Stand f8fc4c644c4fd6331f7006af649a77af296e22c7. Fünf Tests und 1.024 synthetische Muster aus gültigen, fehlenden, ungültigen oder widersprüchlichen Minuten. Vergleich auf identischen Intervallen mit vorab eingegrenzten Zeilen. Hinzu kommen 15 lokale Tests.

**Entscheidung** · [Acht Forschungsarchive](archive41.csv) beibehalten, keine weiteren Stopps oder Freigaben. RE134 und RE81 künftig unverändert ab dokumentierter Auswahl vergleichen. Kein Marktphasenfilter auf Grundlage dieser Auswertung. ALGO benötigt passende Empfangszeiten und volle Markttiefe. MT benötigt die verwendeten Einzelkontrakte und tatsächlich zuordenbare Kosten.

## Wiederholung

In einer frischen Arbeitskopie mit den in check60.sh und ../sa01-20/sa_inputs.sh genannten Git-Objekten, Python 3.12, pandas und NumPy im Ordner sa41-60 `sh check60.sh --from-clone` ausführen. Für die lokale Prüfung wurden die fixierten Eingaben über GitHub einzeln bereitgestellt und `sh check60.sh` in einem separaten Ordner ausgeführt. Alle zwölf Prüfsummen und sechs erzeugten Dateien stimmten überein. Optional erzeugt extract51.py aus den fünf ZIP-Dateien die gespeicherten Auszüge neu. Die Archiv-IDs und SHA-256 stehen im Auszug. Externer Abgleich mit `PYTHONPATH=../sa01-20:../sa21-40 python compare59.py PFAD_ZU_SA59_CLAUDE PFAD_ZU_SA51_COPILOT`.