# M20.191–195 · Was ein passives Kauflimit bewirkt hätte

**Keine Freigabe.** Bei 39 der 150 Einstiege unterschritt der Kurs das zulässige Limit. Das ist keine empirische Ausführungsquote. Zeitgleiche Geld- und Briefkurse, Warteschlangen, Latenzen und tatsächliche Ausführungsberichte fehlen. Die historischen Kerzen ermöglichen nur Szenarien.

**191–192.** Für jeden ursprünglichen OKX-Long aus [M20.161](../m20161/README.md) setzen wir ein hypothetisches Limit am Schlusskurs der unmittelbar vor dem Einstieg beendeten Viertelstunde. In 110 Fällen lag es mindestens auf dem ersten gehandelten Kurs des Einstiegsintervalls. Diese Fälle entfallen. Die restlichen 40 Limits gelten für genau eine Viertelstunde. Ein Tief blieb oberhalb des Limits, keines berührte es nur, 39 unterschritten es. Die Eröffnung dient als Näherung für die Prüfung eines passiven Auftrags. Sie kann keine Annahme durch die Börse und keine Reihenfolge innerhalb der Kerze nachweisen.

**193.** Wenn ein Auftrag ausgeführt wird, kaufen wir für 100 USDT zum Limit. Der reguläre Verkauf erfolgt 24 Stunden nach dem ursprünglichen Einstiegszeitpunkt. Wir rechnen das Funding mit der angepassten Stückzahl ab. Nicht ausgeführte Aufträge verfallen ersatzlos. Alle Summen in USDT bei 14 Basispunkten je Seite einschließlich Funding. Keine Verzinsung, keine Umschichtung. Die Tabellenwerte beschreiben Handelsbeiträge bei gleichem Nominal je Einstieg.

| Jahr | Durchhandelt / alle | Taker alle | Taker nur durchhandelte Fälle | Limit bei allen durchhandelten Fällen | Limit bei zufälliger Hälfte |
|---|---:|---:|---:|---:|---:|
| 2024 | 22 / 77 | 112,24 | 43,10 | 43,44 | 21,72 |
| 2025 | 7 / 41 | 29,20 | 2,02 | 2,09 | 1,04 |
| 2026 | 10 / 32 | 0,50 | 7,07 | 7,30 | 3,65 |

**194.** Für jede Anzahl k von null bis zur Zahl der durchhandelten Limits liefert bounds die Summe der k schlechtesten und besten Ergebnisse sowie den Erwartungswert bei gleichverteilten Teilmengen. Der Erwartungswert entspricht k geteilt durch die Anzahl aller durchhandelten Fälle mal deren Gesamtergebnis. Die [Ergebnistabelle](maker191.csv) zeigt exemplarisch 50 % und vollständige Ausführung der durchhandelten Limits. Bei ungerader Anzahl wird für 50 % zwischen den beiden benachbarten Anzahlen gleich gewichtet. Die Auswahl der konkreten Aufträge ist wesentlich. Bei elf von 22 Ausführungen im Jahr 2024 reichen die Ergebnisse von −25,19 bis +68,63 USDT. Das sind rechnerische Grenzen, keine Konfidenzintervalle.

**195.** 2026 beträgt der Vorteil durch den Limitpreis bei vollständiger Ausführung der zehn Fälle nur rund 0,22 USDT. Der übrige Unterschied zur Gesamtgruppe entsteht durch die ausgelassenen Einstiege. Eine rein hypothetische Verbilligung des Einstiegs um zwei Basispunkte spart je Ausführung weitere 0,02 USDT. In den beiden Vorjahren bleibt selbst bei diesem Rabatt und vollständiger Ausführung aller durchhandelten Limits das Ergebnis hinter der Gesamtgruppe zurück. Die Tabelle enthält zusätzlich die Rechnung mit sieben Basispunkten je Seite. Reale Ausführungswahrscheinlichkeiten bleiben offen.

[Alle 168 Kombinationen](bounds194.csv) zeigen die Ergebnisspanne für jede mögliche Anzahl vollständig ausgeführter Orders. Teilausführungen sind nicht modelliert.
