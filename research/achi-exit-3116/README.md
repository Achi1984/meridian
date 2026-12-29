# Achi #3116 · Gewinnsicherung im Rechenbeispiel

Die sechs handgebauten Kurswege sind reine Funktionstests. Es gibt keine Markt-, Konto- oder Holdoutdaten und keine Anbindung an Bots. Die Häufigkeit der Szenarien ist willkürlich. Die Mittelwerte haben keine Prognosekraft.

Im Verzeichnis mit Python 3.10+ ausführen.

```sh
python3 -B -m unittest -v
python3 -B exits.py
```

Jeder Fall startet separat mit 1.000 Recheneinheiten. Ein Spotkauf zur ersten Eröffnung verbraucht einschließlich Kosten das gesamte Kapital. Ohne Hebel, Funding, Wiedereinstieg oder Verzinsung. Der Verkauf erfolgt zur Eröffnung nach dem auslösenden Schlusskurs, spätestens zur neunten Eröffnung. Ein Kurssprung geht somit vollständig in die Abrechnung ein. Intraperiodische Hochs und Tiefs sowie die verfügbare Orderbuchtiefe werden nicht modelliert.

- **fixed** hält acht Perioden.
- **trailing** verkauft nach einem Schlusskurs mindestens 5 % unter dem bisherigen Höchststand aus Einstieg und Schlusskursen.
- **dynamic** zieht denselben Abstand dauerhaft auf 2 % zusammen, sobald der Höchststand mindestens 10 % über dem Einstieg liegt.

Modellkosten pro Seite sind 10 Basispunkte Gebühr, 5 halber Spread und 10 Slippage. Im Stressfall gelten insgesamt 50 Basispunkte pro Seite. Die Kaufmenge berücksichtigt diese Kosten bereits.

| Netto pro 1.000 | Fix | Nachlaufend | Dynamisch |
|---|---:|---:|---:|
| Mittelwert, einfache Kosten | 36,47 | 51,40 | 38,13 |
| Mittelwert, doppelte Kosten | 31,30 | 46,15 | 32,95 |
| Umkehr, doppelte Kosten | 19,75 | 69,25 | 108,86 |
| Erholung, doppelte Kosten | 207,86 | 207,86 | 108,86 |
| Kurslücke, doppelte Kosten | −59,45 | −89,15 | −108,96 |

Umkehr und Erholung haben beim dynamischen Verkauf denselben beobachteten Kursverlauf. Der spätere Unterschied lässt sich zu diesem Zeitpunkt nicht erkennen. Im Lückenfall fällt der nächste Eröffnungskurs von einem Schlusskurs von 110 auf 90. Eine engere Schwelle garantiert keinen Mindestgewinn.

Vor jeder späteren Messung mit Marktdaten sind Regelstand, Zeitfenster und Freigaben gemäß dem rollierenden Vertrag gesondert nachzuweisen. Keine Optimierung oder Aktivierung.
