from sizing53 import load,D
from datetime import datetime,timezone
a=load('receive52.json','cb87ea5e56f0b9144eead6ae47fc349b73c5bce0024f8d0a7dfb0bcaa27cfffb')
m=load('gate55.json','871054faf7c2e5736a3bbc3ab1093b7eb6617393c3af8910db7065b95ada156a')
s=load('sizes53.json','e2c780f5ec66f656131ff6e36b0dbd22c4fa67f31552ad3d886125a282191569')
def time(t):return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%d. %H:%M:%S.%f')[:-3]
def table(head,rows):
    print('<div><table><tr>'+''.join('<th>'+v+'</th>' for v in head.split('|'))+'</tr>')
    for row in rows:print('<tr>'+''.join('<td>'+str(v).replace('.',',')+'</td>' if not isinstance(v,str) or ':' not in v else '<td>'+v+'</td>' for v in row)+'</tr>')
    print('</table></div>')
print("""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Meridian · ECO51–55</title>
<style>body{margin:auto;max-width:970px;padding:4%;font:16px/1.5 system-ui;color:#162f46}h2{border-top:2px solid #08786d;padding-top:12px}strong{color:#934400}div{overflow:auto}table{width:100%;border-collapse:collapse;font:14px system-ui;white-space:nowrap}td,th{padding:9px;text-align:right}th{background:#153853;color:white}tr:nth-child(even){background:#eaf4f5}@media print{div{overflow:visible}td,th{padding:4px;font-size:10px}h2{break-after:avoid}}</style>
<main>MERIDIAN · 27.12.2026 · ECO51–55
<h1>Wann war eine Entscheidung möglich?</h1>
<strong>Beide Kandidaten bleiben gesperrt.</strong> Die zeitlichen Annahmen der früheren Buchvergleiche reichen für eine Freigabe nicht aus. Alle Zeitangaben in den Ereignistabellen beziehen sich auf Dezember 2026 in UTC.
<h2>ALGO 240 · Vier frühere Datenstände bestätigt</h2>
<p>Die Prüfsummen der 97 Kerzen und Fundingdaten stimmen in jedem vorherigen Lauf überein. Alle vier Signale lassen sich daraus rekonstruieren. Die frühere Ausgabe belegt die Daten spätestens nach 9 Minuten 50,57 Sekunden im Median. Von dort bis zum Einstiegsaufruf vergingen im Median 15 Minuten 49,06 Sekunden. Die Mediane sind getrennt berechnet. Der frühere Lauf verarbeitete den Einstieg noch nicht.</p>""")
table('Nr.|Modellstart|Daten spätestens|Einstiegsaufruf|Erster Handel ab Start, ms',[[r['n'],time(r['at']),time(r['inputs_by']),time(r['inputs_by']+r['remaining_ms']),q['first_ts']-q['opening']] for r,q in zip(a['rows'],s['ALGO']['rows'])])
print('<h2>Positionsgröße · Die frühen Vergleiche sind rückblickend</h2><p>Die Kontraktzahl hängt vom Eröffnungspreis ab. In 9 der 16 Bewertungen war selbst der erste Handel noch nicht im Marktarchiv sichtbar. Für keine der übrigen sieben liegt ein zeitgerechter lokaler Empfangsnachweis vor. Jede Zeile umfasst dieselben vier Einstiege.</p>')
table('Verzögerung ms|Buch vor erstem Handel|Über 1.000 USDT|Inklusive Gebühr darüber',[[d,x['book_before_print'],x['above'],x['with_fee_above']] for d,x in m['grid'].items()])
print("""<p>Beim späteren Buchvergleich überschritt ALGO sein Vergleichsnominal nie. Bei WLD lagen 9 von 18 Einstiegen über 100 USDT, mit Gebühr 11. Das sind rechnerische Abweichungen. Die tatsächliche Kapitalbindung ist unbekannt.</p>
<h2>WLD · Signal vor Stopp, Buchung danach</h2>""")
table('Nr.|Erster Handel|Signalempfang|Stoppberührung|Empfang Einstiegskerze',[[r['n']]+[time(r[k]) for k in ['open_print','signal_observed','stop_time','entry_receipt']] for r in m['stops']])
print('<p>Beide Ausbrüche sind aus den 48 vorangehenden Kerzen bestätigt. Die Modellpreise basieren auf früheren Eröffnungskursen. Zwischen Signal und Berührung gab es Marktaktivität.</p>')
table('Nr.|Richtung|Modellpreis|Handelsspanne|Gleich gut oder besser',[[r['n'],'Short' if r['side']==-1 else 'Long',r['paper_entry'],str(r['low'])+' – '+str(r['high']),str(r['at_or_better'])+' von '+str(r['print_count'])] for r in m['stops']])
print("""<p>Damit wäre ein Einstieg zeitlich denkbar. Handelspreise belegen weder verfügbare Tiefe noch einen eigenen Abschluss. Bei Nr. 16 fiel der Empfang des vorigen Ausstiegs mit dem neuen Signal zusammen. Eine geordnete Wiederanlage ist ungeklärt.</p>
<h2>Kosten · Späte Buchreferenz aus ECO40</h2><p>USDT je Stichprobe. Die Buchpreise enthalten den modellierten Einfluss der Markttiefe. Gebühren je Seite 7 bzw. 8 Basispunkte. Negatives Funding ist eine Gutschrift. Im Stressfall verdoppeln sich Gebühren, Abweichungen zur Buchmitte und belastendes Funding.</p>""")
table('Kandidat|Paare|Brutto|Gebühren|Funding|Handelsnetto|Stress',[[k,m['costs'][k]['count']]+[f"{D(m['costs'][k][v]):.4f}" for v in ['gross','fees','funding','proxy','stress']] for k in ['ALGO','WLD']])
print("""<p>Bei WLD verbrauchen bereits 0,04 USDT zusätzliche Kosten den gesamten rechnerischen Überschuss. Die Suche im Meridian-Postfach ergab keine passenden Dezemberbelege. Hosting, Actions, Speicher, KI, Daten und Arbeitszeit sind nicht vollständig zugeordnet. Vollkosten und Steuern bleiben offen.</p>
<h2>Empfehlung</h2><p>Für ALGO zunächst den Empfang und eine zum Entscheidungszeitpunkt bekannte Menge nachweisen. WLD zurückstellen. Keine neuen historischen Varianten. Keine Freigabe für Betrieb oder Echtgeld. 81 künstliche Kosten- und Budgetfälle mit archivierten Claude- und Copilot-Modulen stimmen überein. Externe Abnahme offen.</p>
<p>Quellen im privaten Paket · proof, tape40, receive52.json, wld51.json, sizes53.json, costs54.json und gate55.json. Entwicklungsgrenze 30.11.2026. M19.183 eingefroren und 2027 gesperrt.</p></main></html>""")
