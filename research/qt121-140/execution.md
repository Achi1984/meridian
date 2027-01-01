# QT126–135 · Ausführbarkeit und Finanzierung

[Prüfergebnis](execution140.json) zu [#3505](https://github.com/Achi1984/meridian/issues/3505) vom 1. Januar 2027. Beide Modelle bleiben ohne belastbare Kelly-Größe. Keine Änderung der laufenden Konten.

## QT126–130 · ALGO 120

Der [V12.61-Stand](https://github.com/Achi1984/meridian/blob/c046998b369e0b828b5e715c3ff1c4ed936f279e/state.json) bis 13 Uhr UTC liegt 90 Minuten nach QT100. Das Konto ist ohne offene Position. Zahl und Gesamtsumme der Abschlüsse sind gleich geblieben. Die [18 Einzelvorgänge](legs140.csv) sind die ALGO-120-Zeilen aus [TS61](https://github.com/Achi1984/meridian/blob/ebcc356fabcc8023e0045d1e49bb78a7d7af654f/research/ts61/legs.csv). Der Abgleich mit [QT51](../qt41-60/proxies.csv) umfasst die neun einzelnen Ergebnisse und die Summe gegen den neuen Kontostand. Die Prüfung deckt keine neuen Buchungszeilen seit QT100 ab.

| Rechnung | USDT |
|---|---:|
| Paper-Modell, 7 Basispunkte je Seite | +68,42 |
| Veränderung nur durch spätere Einstiegspreise | −22,81 |
| Weitere Veränderung durch spätere Ausstiegspreise | +42,69 |
| Beide Minutenpreise, 7 Basispunkte je Seite | +88,29 |
| Beide Minutenpreise, 14 Basispunkte je Seite | +75,62 |

Zwischen Modellzeit und Eingang der Beobachtung vergingen 17,67 bis 38,04 Minuten, Median 26,95 Minuten. Der Preisvergleich nutzt das Open der ersten vollen Minute danach. Je Long-Einstieg werden 1.000 USDT investiert, die Ausstiegsgebühr hängt vom Verkaufswert ab. Der gebuchte Finanzierungsbetrag bleibt unverändert. Die Zerlegung hängt von der Reihenfolge des Preisersatzes ab.

Nur vier der neun Geschäfte verbessern sich bei 7 Basispunkten, eines wechselt das Vorzeichen. Ohne die größte Verbesserung fällt der Abstand zum Modell von +19,88 auf −17,67 USDT. Das ist eine nachträgliche Einflussdiagnose. Es fehlen bei allen 18 Vorgängen zeitgleiche ausführbare Kurse und Börsenbestätigungen. Unbekannte Teilausführungen und Stoppreihenfolgen bleiben offen.

## QT131–135 · MT

Das [MT-Modell](https://github.com/Achi1984/meridian/blob/bf5ee9b4a843a7306640b07a3438cbe5b5c53261/meridian-forward-mt.json) entspricht bytegenau dem früheren Prüfstand. Bis 31.12. zeigt die Kurve −1,5721 %, am noch offenen 01.01. um 03:46 UTC −1,5032 %. Maximaler Rückgang über die gemeldeten Tagespunkte inklusive Startwert 1,8423 %. Die ausgewiesenen 0,056 % Kosten werden nicht erneut abgezogen.

Die [SA56-Prüfung](../sa41-60/mt56.py) findet für keinen der 16 abgelaufenen UTC-Tage eine vollständige Bestätigung aller Märkte. Für neun Instrumente und 15 Übergänge fehlen sämtliche 135 Finanzierungsnachweise einschließlich etwaiger bestätigter Nullbeträge. Dies sind Kalenderraster, keine nachgewiesenen Fälligkeiten. Historisch korrigiertes Netto bleibt offen.

Je 1.000 USD Referenzkapital ergeben sich aus dem letzten Gewichtssatz 309,60 USD Bruttoexposition und −275,80 USD netto. Ein einmaliger hypothetischer Abzug von 1 bzw. 2 Basispunkten auf sämtliche Absolutbeträge belastet das Modell zusätzlich um 0,03096 bzw. 0,06192 USD. Dieser einheitliche Stresstest ersetzt keine Instrumentenhistorie und wird nicht auf frühere Tage hochgerechnet.

## Wiederholung

Im Ordner research/qt121-140 mit Python 3.11+ und den benachbarten Forschungsordnern genügt `sh run_exec.sh`. Fünf Tests und eine erneute Berechnung mit fixierten Prüfsummen. Optional gleicht `sh run_exec.sh --verify-clone` die drei lokalen Quellen mit den historischen Git-Objekten ab, sofern alle Datenzweige verfügbar sind.
