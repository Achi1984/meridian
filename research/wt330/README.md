# WT301–330 · Kaskadenstärke, Druck und Übertragbarkeit

**2. Januar 2027 · Kein neuer Filter und keine Aktivierung.** Keiner der beiden vorab definierten Zusammenhänge ist auf allen drei Märkten stabil positiv. Die Regel bleibt unverändert. Auch eine Umkehr der vermuteten Zusammenhänge ist damit nicht validiert.

[Bedingungen vor dem Abruf](PLAN.md) · [Methode und Befehle](METHOD.md) · [Ergebnisse](results.json) · [Tagesauslassungen](omitted.json) · [Kandidaten](ledger.csv) · [Stunden](hours.csv) · [Quellnachweise](sources.json)

## WT301–310 · Sind stärkere Kaskaden profitabler?

2.–22. Mai 2026 UTC, Binance USD-M. Der Anteil des sichtbaren Liquidationsnominals am Viertelstundenumsatz wird mit dem späteren Nettobeitrag der Kaskadenfolge verglichen. Eine positive Rangkorrelation würde für die Hypothese sprechen. Alle Signale vor Belegung, einschließlich überlappender Positionen.

| Markt | Bekannte Signale | Signaltage von 21 | Spearman ρ | Je ein Tag ausgelassen |
|---|---:|---:|---:|---:|
| SOL | 109 | 18 | −0,270 | −0,331 bis −0,205 |
| AVAX | 19 | 9 | +0,149 | −0,064 bis +0,358 |
| LINK | 18 | 8 | −0,416 | −0,535 bis −0,336 |

Auf SOL und LINK gingen höhere gemeldete Anteile tendenziell mit schwächeren Ergebnissen einher. Auf AVAX hängt bereits das Vorzeichen von einzelnen Tagen ab. Ein Mindestvolumen lässt sich hieraus nicht begründen.

## WT311–320 · Bleibt der Druck in Kaskadenrichtung bestehen?

Die Tabelle zeigt den mittleren Nettobeitrag pro Kandidat bei 7 bp je Seite inklusive Funding in Basispunkten des Kontos. Die ersten beiden Spalten beziehen sich auf die breitere Diagnose mit OI-Rückgang, positivem BTC-Verlauf und positivem Anfangsdruck. Die letzte Spalte beschränkt die Differenz auf die unveränderte Regel, die zusätzlich einen Rückgang des Drucks verlangt.

| Markt | Fortgesetzt (n) | Erschöpft (n) | Differenz | Differenz nur WT180 |
|---|---:|---:|---:|---:|
| SOL | −20,43 (54) | +4,84 (77) | −25,27 | −14,12 |
| AVAX | +24,25 (8) | −20,26 (12) | +44,51 | +25,47 |
| LINK | +34,35 (13) | −36,48 (11) | +70,84 | +41,69 |

Die Vorzeichen der beobachteten Druckdifferenzen bleiben beim Weglassen jeweils eines Tages erhalten. Die Märkte widersprechen einander. Innerhalb der Basisregel kann die Differenz je nach fehlenden Meldungen auf SOL zwischen −44,05 und +11,35 bp liegen, auf AVAX zwischen −220,70 und +226,33 und auf LINK zwischen −221,36 und +228,01. Damit bleibt selbst die Richtung unsicher.

## WT321–330 · Was lässt sich über das Konto sagen?

Je Markt separat 150 USDT Startkapital. Mögliche Endstände unter unterschiedlichen Annahmen über fehlende Signale. Ausstiege erfolgen nach der ursprünglichen Regel. Die Spaltenüberschriften geben Kosten je Seite an.

| Markt | Archivstunden | Optionale Signale | Belegbare Trades | 7 bp | 14 bp | 21 bp |
|---|---:|---:|---:|---:|---:|---:|
| SOL | 472/504 | 23 | 20 | 148,88–156,99 | 146,12–154,09 | 143,41–151,24 |
| AVAX | 199/504 | 222 | 11–31 | 119,97–180,29 | 116,63–176,66 | 113,38–173,10 |
| LINK | 247/504 | 206 | 13–36 | 104,81–176,31 | 101,41–172,42 | 98,11–168,62 |

Alle Spannen enthalten den Startwert. Selbst bei SOL mit 20 Trades in jedem Szenario können fehlende Meldungen verändern, welche Einstiege tatsächlich frei sind. Es gibt keinen beobachteten eindeutigen Endstand. Für AVAX und LINK fehlt jeweils mehr als die Hälfte der Stunden. Ein HTTP 404 unterscheidet nicht zuverlässig zwischen ruhigen Stunden und Datenverlust. Eine vollständige unabhängige Bestätigung steht aus.

Die nächste sinnvolle Prüfung erfordert ein durchgehendes Empfangsprotokoll mit Verbindungsnachweis auch für Stunden ohne Meldungen. Die vorliegende Studie startet keinen Dienst. iOS bleibt pausiert, Paperbots und M19.183 bleiben unverändert.

## Gegenprüfung

- [Claude #3915](https://github.com/Achi1984/meridian/blob/7457464b032f6cec36fe43dbdde6b7b771c86127/research/wt330-claude/rank_ref.py) bestätigt 66 Rangkorrelationen einschließlich der Tagesauslassungen.
- [GitHub Copilot #3920](https://github.com/Achi1984/meridian/blob/3686322624e0232dc97cdae7c6a5a449e138e878/research/wt330-copilot/pressure_ref.py) bestätigt 12.096 Druckklassifikationen über beide Richtungen.
- Neun lokale Tests. Die Referenzen aus WT300 bestätigen zusätzlich alle 626 modellierten Ausstiege und 1.878 Nettoergebnisse einschließlich optionaler und nur diagnostischer Fälle. Das ist eine Kontrolle der Rechnung, keine unabhängige Quelle für die Liquidationsmeldungen.
- [Marktdaten und verworfener Erstversuch](https://github.com/Achi1984/meridian/actions/runs/53261494080) · [Korrigierter Abruf](https://github.com/Achi1984/meridian/actions/runs/53261622060) · [Nachprüfung über denselben Anbieter](https://github.com/Achi1984/meridian/actions/runs/53262592409)

Alle 594 [erneut geprüften Marktstunden](retry.csv) lieferten auch am zweiten Endpunkt desselben Anbieters HTTP 404. Beide Abrufe beschreiben dieselbe Datenquelle.
