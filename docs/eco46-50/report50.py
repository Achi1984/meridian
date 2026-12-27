from replay50 import BASE,load,D
import timing46,archive49
data=load(BASE/'replay50.json','766f26a9f2a099c286760cd777e253b0c65a94de206f8d953bb2645cdfbfa93c')
assert timing46.run()['medians']['entry']['wait_ms']==1541760
assert archive49.run()['exit_price'] is None
def fmt(x):return f'{D(x):.2f}'.replace('.',',')
print("""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Meridian · ECO46–50</title>
<style>body{margin:auto;max-width:970px;padding:4%;font:16px/1.5 system-ui;color:#162f46}h2{border-top:2px solid #08786d;padding-top:12px}strong{color:#934400}div{overflow:auto}table{width:100%;border-collapse:collapse;font:14px system-ui;white-space:nowrap}td,th{padding:9px;text-align:right}th{background:#153853;color:white}tr:nth-child(even){background:#eaf4f5}@media print{div{overflow:visible}td,th{padding:4px;font-size:10px}h2{break-after:avoid}}</style>
<main>MERIDIAN · 27.12.2026 · ECO46–50
<h1>Was eine frühere Ausführung verändert hätte</h1>
<strong>Freigabe gesperrt · Nur Buchpreise aus der Betriebsdiagnose</strong>
<p>Die vier ALGO-Abschlüsse fallen bei früherer Bewertung durchgehend schwächer aus. Bei WLD hängt die gesamte rechnerische Verbesserung von zwei Stopps mit ungeklärtem Positionsstatus ab.</p>
<h2>ECO46 · Wo die Zeit vergeht</h2>
<p>Ab modelliertem Einstieg vergehen bei ALGO 240 zunächst 15 Minuten bis zum Abschluss der Einstiegskerze und 90 Sekunden Reserve. Bis zum ersten passenden regulären Termin kommen 3 Minuten 30 Sekunden hinzu. Weitere 5 Minuten 41,76 Sekunden vergehen im Median bis zum Aufruf. Gesamtzeit 25 Minuten 41,76 Sekunden. Die Ursache der letzten Verzögerung ist offen. Der anschließende Prozess dauert im Median 1,062 Sekunden.</p>
<p>Die folgenden vier Verzögerungen sind Annahmen ab modelliertem Kerzenbeginn bei ALGO und ab erster Stoppschwellenberührung bei WLD. Verwendet wird jeweils das erste danach aktualisierte Orderbuch. Alle Werte außer Zeitangaben in USDT. Positive Differenzen bedeuten eine Verbesserung gegenüber der späten ECO40-Buchrechnung.</p>""")
for a in ('ALGO','WLD'):
    if a=='ALGO':
        print('<h2>ECO47 · ALGO 240</h2><p>Vier bestehende Paare mit früherem Ein- und Ausstieg. Späte Referenz 72,69 USDT. Die heutige Verarbeitung kann die frühen Zeitpunkte nicht erreichen. Wann das Signal tatsächlich verfügbar war, bleibt unbekannt.</p>')
    else:
        print('<h2>ECO48 · WLD</h2><p>18 Abschlüsse mit elf neu bewerteten Stopps. Späte Referenz 0,03 USDT. Alle 44 Buchwerte und Zeitpunkte wurden unabhängig aus den Tagesarchiven nachgerechnet. Bei Nr. 6 und 16 wurde die Stoppschwelle 24 Minuten 31 Sekunden bzw. 10 Minuten 18 Sekunden vor Empfang der Einstiegskerze berührt. Das Signal war bekannt. Ob eine Position bestand, ist offen.</p>')
    print('<div><table><tr><th>ms</th><th>Handelsnetto</th><th>Stress</th><th>Gebühren</th><th>Funding</th><th>Δ netto</th>'+('<th>Δ ohne 6, 16</th>' if a=='WLD' else '')+'<th>Zusatzzeit max. ms</th></tr>')
    for d,r in data[a].items():
        keys=['proxy','stress','fees','funding','delta']+(['delta_other'] if a=='WLD' else [])
        print('<tr><td>'+d+'</td>'+''.join('<td>'+fmt(r[k])+'</td>' for k in keys)+'<td>'+str(r['max_gap_ms'])+'</td></tr>')
    print('</table></div>')
print("""<p>Die letzte Differenzspalte bei WLD isoliert den Beitrag der übrigen neun Stopps. Beide auffälligen Fälle bleiben im Gesamtergebnis. Die Verzögerungen liefern keine zusätzlichen unabhängigen Beobachtungen.</p>
<h2>ECO49 · ALGO 480</h2><p>Fünf von sechs Vorgängen belegt. Beide Antworten zum 27.12. waren zwischengespeicherte 404-Meldungen. Die Datei vom 26.12. war trotz fehlendem Katalogeintrag teilweise abrufbar. Die Verfügbarkeit am Ursprungsserver bleibt offen. Keine Rangfolge.</p>
<h2>ECO50 · Wirtschaftliche Entscheidung</h2><p>Die Buchrechnung berücksichtigt Tiefe, Gebühren von 7 Basispunkten je Seite für ALGO bzw. 8 für WLD und Funding anhand von Markpreisen. Negatives Funding bedeutet eine Gutschrift. Der Stresstest verdoppelt Gebühren, Abweichungen zur Buchmitte und belastendes Funding. Steuern, Betrieb und Zeitaufwand sind offen. Die retrospektiv festgehaltenen Mengen belegen keine mögliche Ordergröße zum früheren Zeitpunkt.</p>
<strong>Kein Umbau und keine Freigabe.</strong> Zuerst die Zeitbelege für Signalempfang, Positionseröffnung und Stopps klären. Keine Auswahl nach dem besten Zeitwert. M19.183 bleibt eingefroren und 2027 gesperrt. Externe Gegenprüfung offen.
<p>Quellen im Paket · timeline46.json, replay50.json, verify48.json, check49 und end50/README.md.</p></main></html>""")
