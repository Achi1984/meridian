# WT241–270 · SOL über Oktober und November 2026

**Keine Handelsfreigabe.** Selbst der günstigste mit den bekannten Daten vereinbare Modellpfad bleibt bei einfachen Kosten unter dem Startkapital. Der Sammler hat den Wiederanlauftest bestanden. Ein Dauerbetrieb wurde nicht aktiviert.

[Methodik](METHOD.md) · [Prüfplan](PLAN.md) · [Stunden](coverage.csv) · [Durchgehende Pfade](paths.json) · [Dezember-Trades](contacts.csv) · [Betriebsprobe](rehearsal.json) · [Anleitung](OPS.md)

## Zwei Monate ohne Kontorücksetzung

| Modellrechnung | Trades | Gewinne | Endwert aus 150 USDT |
|---|---:|---:|---:|
| Oktober, nach Einstieg | 33–34 | 9 | 131,08–132,52 |
| November, nach Einstieg | 26 | 14 | 163,59¹ |
| Beide Monate, 7 bp je Seite | 59–60 | 23 | 142,95–144,53 |
| Beide Monate, 14 bp je Seite | 59–60 | 23 | 135,17–136,79 |
| Beide Monate, 21 bp je Seite | 59–60 | 23 | 127,81–129,46 |

¹ Beide Monatsangaben sind separat auf 150 USDT normiert und verwenden einfache Kosten. Die Grenzen im November liegen weniger als einen Cent auseinander. Die gemeinsame Rechnung enthält die über den Monatswechsel gehaltene Position. Historisches Funding ist enthalten. Der Rückgang zwischen Abschlüssen liegt bei einfachen Kosten zwischen 12,48 % und 13,43 %.

**Warum Spannen?** Von 1.464 UTC-Stunden sind 1.425 mit Dateien belegt. 25 Stunden im Oktober und 14 im November bleiben unklar. Die 34.615 gemeldeten Ereignisse ergeben 34.593 Beobachtungen nach Zeitprüfung. An den beiden bereits bekannten Monatsersten stimmen alle 610 berücksichtigten Ereignisse nach Sekunde und Handelsseite mit Tardis überein. Sämtliche 32 möglichen Belegungsfolgen unter den dokumentierten Annahmen wurden durchgerechnet. Im günstigsten Fall verbleiben −3,65 %, im ungünstigsten −4,70 %. Die vollständige Liquidationshistorie ist weiter offen.

## Die neun Verluste aus WT240

In 4.444.554 Einzeltransaktionen vom Einstieg bis zum ersten Kontakt stimmen alle neun Stops und beide Ziele in Richtung und Ausstiegsbalken mit dem Modell überein. Die folgende Tabelle zeigt die maximale günstige Kursbewegung vor Kosten bis zum Stop. Alle Einstiege liegen im Dezember 2026 in UTC.

| Einstieg | Richtung | Bestes Zwischenplus | Minuten bis Stop |
|---|---|---:|---:|
| 06.12. 13:00 | Long | 0,85 % | 37 |
| 06.12. 14:00 | Short | 0,35 % | 81 |
| 06.12. 15:30 | Long | 1,86 % | 429 |
| 06.12. 23:15 | Short | 1,25 % | 166 |
| 07.12. 02:15 | Long | 2,29 % | 736 |
| 07.12. 17:30 | Short | 0,43 % | 54 |
| 07.12. 18:45 | Long | 0,05 % | 18 |
| 07.12. 19:15 | Short | 1,55 % | 857 |
| 08.12. 13:15 | Short | 2,30 % | 294 |

Vier Trades lagen vor dem Stop mehr als 1,5 % im Plus, zwei davon mehr als 2 %. Vier andere blieben unter 1 %. Der Median der günstigen Bewegung lag bei 1,25 %, der Median der Haltedauer bei 166 Minuten. In fünf der neun Verlustfälle hatte sich der gerichtete Handelsdruck bereits vor Einstieg ins Negative gedreht. Dies trat auch bei einem der beiden Gewinner auf. [Marktkontext](context.csv). Die kleine Stichprobe begründet keine neue Ausstiegsregel.

Die neun Stops kosteten netto 14,44 USDT, die beiden Gewinner brachten 4,63 USDT zurück. Über alle elf Trades erklären Kursbewegungen −8,31 USDT, Ausführungskosten −1,51 USDT und Finanzierung +0,02 USDT den Verlust von 9,80 USDT. Rundung der Teilbeträge erfolgt erst nach der Rechnung.

## Betrieb und Prüfung

Die temporäre Instanz erfasste eine echte SOL-Zwangsorder nach dem Wiederanlauf. Die Sicherung unter laufendem Betrieb, SHA-256, SQLite-Integrität und Wiederherstellung in eine neue Datei wurden geprüft. Die 32,978 Sekunden lange absichtliche Unterbrechung wurde erkannt. Der Kurztest deckt noch keine vollständige Viertelstunde ab. Prüfung auf dem Zielhost und längerer Betrieb bleiben offen.

22 lokale Tests bestanden. Claude bestätigte die Extrembewegungen auf elf verdichteten Kursfolgen und 1.250 synthetischen Fällen. Copilots Referenz prüfte die Belegung der 255 bekannten Kandidaten und aller abgeleiteten Gesamtpfade. Keine Änderungen an Handelsregeln, iOS, Paperbots oder M19.183.
