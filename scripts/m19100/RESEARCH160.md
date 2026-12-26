# M19.156–160 · Wann hilft PbD bei Meridian?

**Entscheidung vom 26.12.2026** M19.153 als ALGO-Vergleich beibehalten. Das zusätzliche Halten bei einer P-Formation über dem geschätzten Volumenschwerpunkt kostete 12,43 USDT. Beide eigenständigen Handelsregeln verloren auf allen sechs Märkten über den Gesamtzeitraum bei beiden Kostenstufen. Keine Aktivierung oder Änderung der Paperbots.

[Vorabplan](https://github.com/Achi1984/meridian/issues/2727) · [360 Kontoläufe](scores160.csv) · [Prüfkriterien](gates160.csv) · [180 eigenständige Läufe](standalone160.csv) · [Kostenzerlegung](costs160.csv)

## M19.156 und M19.157 · Messbare Annäherung

Die folgenden Regeln sind eine eigene Operationalisierung für Meridian. Sie bilden nur ausgewählte Elemente des diskretionären PbD-Handels ab.

- Für P und b vergleichen wir den Impuls der ersten zwei Stunden mit der Spanne der nächsten zwei Stunden. Der Impuls vom ersten Eröffnungs- bis zum achten Schlusskurs muss absolut größer sein als die zweite Spanne. Bei P bleiben alle acht folgenden Tiefs oberhalb der Impulsmitte, bei b alle Hochs darunter.
- Andernfalls gilt D, wenn die absolute Kursänderung über vier Stunden höchstens ein Viertel der gesamten Handelsspanne ausmacht. Alle übrigen Fälle bleiben neutral.
- Das Profil nutzt 96 abgeschlossene OKX-Viertelstunden, aufgeteilt auf 24 gleich breite Preisintervalle. Einzelabschlüsse je Preis fehlen. Die Hauptrechnung verteilt das Volumen jeder Kerze gleichmäßig über die berührten Intervalle. Die Gegenrechnung ordnet es vollständig dem Mittel aus Hoch, Tief und Schluss zu (HLC3).
- Der Point of Control (POC) liegt in der Mitte des volumenstärksten Intervalls. Für die Value Area kommen die jeweils volumenstärkeren direkten Nachbarn hinzu, bis mindestens 70 % erfasst sind. Gleichstand bevorzugt den niedrigeren Preis. VAL und VAH sind die äußeren Grenzen. Alle drei Preisangaben sind Schätzungen. Nur der POC beeinflusst den Verkauf.

[157 Entscheidungsfenster](profiles160.csv) · [Claude-Referenz](https://github.com/Achi1984/meridian/issues/2728). Bei beiden Verfahren stimmen die Indizes von POC, VAL und VAH in allen 314 Profilen mit der unabhängigen Berechnung aus denselben Gewichten überein. Das prüft die Rechenregel. Die Verteilung innerhalb der Kerzen bleibt unbekannt.

## M19.158 · Erklärt das Muster den Wechsel nach 2025?

Bei den [35 ersten OI-Treffern im Adaptive-Konto](oi160.csv) vergleichen wir den früheren Verkauf zum damaligen Ausführungspreis mit dem regulären Adaptive-Verkauf bei gleicher Menge. Positiv bedeutet Vorteil des früheren Verkaufs. 14 Basispunkte je Seite inklusive modellierter Slippage, Funding zusätzlich.

| Struktur | 2024–25 besser / Fälle | Differenz USDT | 2026 besser / Fälle | Differenz USDT |
|---|---:|---:|---:|---:|
| P | 2/2 | +40,60 | 3/3 | +15,29 |
| b | keine | – | keine | – |
| D | 0/1 | −15,57 | keine | – |
| Neutral | 4/18 | −348,59 | 8/11 | +38,66 |

Bei allen fünf P-Fällen lag der Kurs über beiden POC-Schätzungen. Drei hatten keine bestätigte Kaufstärke, zwei hatten sie. Der frühe Verkauf brachte zusammen +55,89 USDT, davon +31,91 in einem einzigen Fall. Das ist eine nachträgliche Beobachtung. Den Wechsel zwischen den Zeiträumen sehen wir vor allem in den 29 neutralen Fällen. Die Klassifikation erklärt ihn damit kaum.

## M19.159 · P als Grund zum Weiterhalten

Nur bei einem bereits von M19.153 vorgesehenen Verkauf prüfen wir, ob eine P-Formation vorliegt und die letzte abgeschlossene Kerze über dem POC schließt. In diesem Fall gilt wieder Adaptive. Kontrollmärkte und Zeitverzug wie in [M19.155](RESEARCH155.md). 1.000 USDT, 29.01.2024 bis einschließlich 20.12.2026, 14 Basispunkte je Seite. Der Drawdown basiert auf realisierten Verkäufen.

| ALGO | Netto USDT | Ohne beste fünf Wochen | Drawdown |
|---|---:|---:|---:|
| Adaptive | 716,19 | 60,02 | 8,49 % |
| M19.153 | 767,67 | 118,44 | 8,49 % |
| M19.159 beide Profilmethoden | 755,24 | 106,00 | 8,49 % |

Beide Methoden verhinderten 2026 einen Teilverkauf und einen vollständigen Verkauf. Das kostete 9,04 und 3,39 USDT. Die fünf P-Fälle der OI-Diagnose und diese beiden Kontoverkäufe betreffen unterschiedliche Auswahlregeln. Nur ein Fall überschneidet sich.

Gegenüber M19.153 verbesserte die Hauptrechnung SOL um 18,63, XRP um 2,58 und DOGE um 7,98 USDT. ETH und ADA blieben unverändert. Bei DOGE ergab die HLC3-Methode nur +6,51 USDT. Alle fünf Vergleichsmärkte blieben ohne ihre besten fünf Wochen negativ. Keine Variante bestand alle sechs Prüfungen gegen beide Kontrollen. Die Vergleiche folgen M19.155 einschließlich des dort dokumentierten fehlenden DOGE-OI-Fensters. Wochen werden nach UTC-Verkaufszeit nachträglich entfernt, ohne die Konten neu zu simulieren.

## M19.160 · Eigenständige Regeln

Zu jeder vollen UTC-Stunde klassifizieren wir die 16 Kerzen unmittelbar vor der letzten abgeschlossenen 15-Minuten-Kerze. Diese letzte Kerze liefert das Signal. Der Schluss über dem Hoch der acht vorherigen Kerzen löst bei P einen Long aus, der Schluss unter dem Tief bei b einen Short. Die Kontrolle base handelt dieselben Ausbrüche ohne Formfilter. D handelt die Rückkehr in die Spanne nach einseitiger Überschreitung der Grenze, unten Long und oben Short. Bei Überschreitung beider Grenzen entfällt der Trade.

Einstieg 15 Minuten nach Signal, Ausstieg vier Stunden nach Einstieg. Je Markt und Regel ein separates Konto, ein Platz, kein Hebel, höchstens das verfügbare Kapital bis 1.000 USDT einschließlich Gebührenreserve. Nur innerhalb des Zeitfensters abgeschlossene Positionen. Funding nach Einstieg bis einschließlich Verkauf. Absolute Nettoergebnisse in USDT bei 14 Basispunkten je Seite.

| Markt | Ausbruch P/b | Rückkehr D |
|---|---:|---:|
| ALGO | −457,40 | −914,50 |
| ETH | −459,55 | −881,47 |
| SOL | −494,17 | −944,29 |
| XRP | −477,46 | −958,77 |
| ADA | −331,20 | −763,23 |
| DOGE | −388,64 | −948,95 |

Auch bei 7 Basispunkten verloren beide Regeln im Gesamtzeitraum auf jedem Markt. Die Kostenzerlegung hält die tatsächlich simulierten Mengen konstant. Bei ALGO verloren die 221 P/b-Trades bereits vor Handelskosten 26,31 USDT einschließlich Funding. Weitere 431,09 USDT entfielen auf die modellierte Ausführung. Bei ADA brachten 870 D-Trades vor Kosten +454,08 USDT, die Ausführung kostete 1.217,31 USDT. Kosten können durch wiederholten Umsatz über dem Startkapital liegen. Die Wochenstreichung ist eine rein rechnerische Diagnose und kann Verluste über dem Startkapital ergeben.

## Reproduktion

Bestehende eingefrorene Archive unter /tmp aus scripts/m19100 verwenden. Für die optionale Gegenprobe ref160.py aus #2728 auf PYTHONPATH legen. Sämtliche 180 Kontrollläufe stimmen mit M19.155 überein. Die Historie wurde bereits untersucht. 2027 bleibt gesperrt. Die simulierten Kurse sind keine gemessenen Paper-Fills.

```sh
python study160.py /tmp
python standalone160.py /tmp
python costs160.py /tmp
python -m unittest test_*13[05].py test_*14[05].py test_*15[05].py test_*160.py
python cross160.py /tmp
```
