# MQ15 · Kapitalverteilung auf 46 OKX-Märkte

Die dynamische Variante erzielte auf 1.000 USDT über sechs Wochen 1,80 USDT mehr und senkte den maximalen beobachteten Drawdown um 0,74 Prozentpunkte. Ohne ALGO oder ohne die beste Einstiegswoche waren beide Varianten negativ. Die Verteilung allein liefert keinen belastbaren Gewinn. Keine Freigabe.

| Verteilung | Kosten | Netto USDT | Max. DD | Ohne beste Woche | Ohne ALGO | Positive Wochen |
|---|---:|---:|---:|---:|---:|---:|
| Gleich | 1× | +3,33 | 6,63 % | −14,46 | −9,50 | 3/6 |
| Dynamisch | 1× | +5,14 | 5,89 % | −11,07 | −7,13 | 3/6 |
| Gleich | 2× | −33,66 | 7,72 % | −44,65 | −45,29 | 2/6 |
| Dynamisch | 2× | −27,17 | 6,54 % | −37,35 | −38,39 | 2/6 |

Je 1.228 Abschlüsse mit gleicher Signalregel. Die beste Woche begann jeweils am 14. Dezember. ALGO war in allen vier Fällen der größte Beitragszahler. Bei einfachen Kosten lieferten 23 von 46 Märkten einen positiven Beitrag. Dynamisch fielen 32,16 statt 36,86 USDT Kosten an. Die höchste beobachtete Nominalquote war mit 88,14 % geringer als bei Gleichgewichtung mit 95,80 %. Die beobachtete Differenz kann also auch auf weniger eingesetztes Kapital zurückgehen. Es gibt keinen gesicherten Vorteil bei gleichem Risiko.

## Vor der Rechnung festgelegtes Verfahren

- Gesamtes vorhandenes Archiv mit 46 Märkten, je 5.760 lückenlose Viertelstunden und 180 oder 360 Funding-Zeitpunkte. Sechs ganze UTC-Wochen vom 09.11. bis 20.12.2026 nach Vorlauf. Die Auswahl der im Archiv erfassten Märkte kann verzerren. Eine Strategie auf mehreren Basiswerten erlaubt keine Aussage über die Unabhängigkeit verschiedener Bots.
- Je Markt dieselbe 240-Minuten-Regel wie MQ09. Letzte Kerze rot, Hoch mindestens 2 % über der Eröffnung des zurückliegenden Stundenfensters, Schluss mindestens 0,5 % unter dem Hoch, Volumen mindestens 1,5-mal Median der 96 vorherigen Kerzen. Modellierter Kauf zur nächsten Eröffnung und Ausstieg 16 Kerzen später. Nur ein gleichzeitiger Trade je Markt. Kein Einstieg ohne planmäßigen Ausstieg im Archiv.
- Gleichgewichtung mit 1/46 oder dynamische Neuberechnung montags 00:00 UTC. Verwendet werden 336 stündliche logarithmische Renditen der letzten 14 Tage aus abgeschlossenen Kerzen. Das Rohgewicht ist eins geteilt durch die Stichprobenvolatilität und nochmals geteilt durch eins plus die mittlere Korrelation zu den 45 anderen Märkten, wobei negative Korrelationen mit null eingehen. Alle Zielgewichte summieren sich auf eins. Unbelegte Anteile bleiben bar. Neue Gewichte gelten nur für neue Positionen.
- Alle Konten starten mit 1.000 USDT. Das Einstiegsbudget ist auf den kleineren Wert aus Kontostand einschließlich offener Gewinne und 1.000 USDT begrenzt. Bestehende Marktwerte reduzieren den Spielraum. Bei Engpässen werden neue Aufträge gemeinsam anteilig gekürzt, einschließlich Reserve für Einstiegskosten. Keine Nachsteuerung offener Trades. Funding zum jeweiligen Eröffnungskurs angenähert, vor Ausstieg und vor neuen Käufen verrechnet. 7 bzw. 14 Basispunkte je Seite inklusive Slippage. Die Kostenvarianten laufen mit eigener Kontorechnung.
- Drawdown aus Eröffnungswerten alle 15 Minuten nach Buchungen. Zwischenzeitliche Ausschläge sowie Mindestgrößen, tatsächliche Spreads und Teilausführungen bleiben offen. Ausschluss der besten positiven Woche nach Einstieg bzw. des besten positiven Marktbeitrags separat durch Subtraktion ohne Neuverteilung. Bekannte Vergangenheit, keine Optimierung, kein unabhängiger Zukunftstest.

## Reproduktion

Vor 2027 Europe/Vienna mit Python und NumPy im Verzeichnis der Studie. Grundlage ist das bestehende GitHub-Actions-Artefakt 17409008188. SHA-256 5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe. Die Datei enthält ausschließlich die für den Lauf freigegebenen historischen Eingaben im genutzten Zeitraum.

    python allocation.py /pfad/zum/archiv.zip
    python -m unittest -v

summary.csv zeigt die vier Konten, weights.csv die dynamischen Zielgewichte und contributions.csv die getrennten Beiträge nach Markt und Einstiegswoche. Die beiden Zerlegungen ergeben jeweils den identischen Kontogewinn und dürfen nicht addiert werden.
