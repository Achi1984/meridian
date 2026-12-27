import json
from datetime import datetime,timezone
from decimal import Decimal as D
from pathlib import Path
from statistics import median
from html import escape
def utc(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat(timespec='milliseconds')[8:23].replace('T',' · ')
def num(x,d=2):
    return 'offen' if x is None else f'{D(str(x)):.{d}f}'.replace('.',',')
def table(head,rows):
    print('<div><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in head.split('|'))+'</tr></thead><tbody>')
    for row in rows:
        print('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row)+'</tr>')
    print('</tbody></table></div>')
a=json.loads((Path(__file__).resolve().parents[1]/'findings40.json').read_text())
b=a['books']
w=a['times']['wld']
print("""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meridian · ECO36–40</title><style>
body{max-width:920px;margin:2.2rem auto;padding:0 16px;font:16px/1.53 system-ui;color:#172e42}
strong,summary,a{color:#006556}h1{line-height:1.13}h2{margin-top:2rem;font-size:1.24rem}div{overflow:auto}
table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}td,th{padding:.52rem;text-align:right}
td:first-child,th:first-child{text-align:left}th{background:#16334b;color:white}tr:nth-child(even){background:#edf5f5}
aside{padding:1rem;background:#fff2de;border-left:4px solid #c46c13}summary{cursor:pointer;padding:10px 0}
</style><strong>MERIDIAN　/　ECO36–40　·　27.12.2026</strong>
<h1>Was die Zeitbelege verändern</h1>
<aside><b>Keine Kapitalfreigabe.</b> ALGO 240 bleibt der erste Prüfkandidat. WLD deckt im Zeitvergleich unter Kostenstress die Handelskosten nicht. Bei ALGO 480 fehlt ausgerechnet der Ausstieg des Verlustgeschäfts.</aside>
<h2>Vergleich der identischen Abschlüsse in USDT</h2>""")
table('Modell|Abdeckung|Paper¹|Buchvergleich²|Kostenstress',[(s,str(b[s]['count'])+'/'+str(total),paper,num(b[s]['proxy']),num(b[s]['stress'])) for s,total,paper in [('ALGO240',4,'46,21'),('WLD',18,'11,51'),('ALGO480',3,'57,92')]])
print("""<p>¹ Nur die jeweils vergleichbaren Abschlüsse. Bei ALGO 480 beträgt der Paperwert für alle drei zusammen +33,90 USDT. Der letzte Ausstiegsbeleg vom 27.12. um 00:09:45 UTC scheitert am fehlenden Tagesarchiv. Der ausgelassene Abschluss liegt im Modell bei −24,02 USDT. Die beiden übrigen Abschlüsse eignen sich nicht für eine Rangliste.</p>
<p>² Archivierte Tiefe unmittelbar vor den protokollierten Referenzzeiten. ALGO zum Programmaufruf, WLD zum Signalempfang und Eingang der Ausstiegskerze. Keine Orderankunft, kein Ausführungsbeleg. Bei vier zeitgleichen WLD-Paaren wurde zuerst der Ausstieg abgezogen. Gebühren von 7 bzw. 8 bp je Seite sind Modellannahmen. Die Rechnung verwendet gerundete Kontraktmengen und Funding zu den jeweiligen Bezugszeiten. Stress belastet zusätzlich den Preisnachteil zur Buchmitte, Gebühren und negative Funding-Salden je Abschluss. Fixkosten und Steuern bleiben offen.</p>
<h2>WLD · 16. Dezember, UTC</h2>""")
t=w[5]
table('Zeit|Ereignis',[(utc(t['signal']),'Signal empfangen, Brief/Geld getrennt erfasst'),(utc(a['touch'][-1]),'Letzter Buchstand vor der Berührung, Brief 0,1858'),(utc(t['stop']),'Erster Trade am oder über dem Short-Stop, Preis 0,1858'),(utc(t['exit_received']),'Ausstiegskerze empfangen, Brief 0,1971')])
print("""<p>Die Modellschwelle 0,185751078 wurde 333,555 Sekunden nach Signalempfang erreicht. Ob schon eine Position samt Stop aktiv gewesen wäre, ist unbekannt. Die Ausstiegskerze kam weitere 24 Minuten und 31,376 Sekunden später. Die bisherige Rechnung mit 17 Abschlüssen lag bei +8,00 USDT. Der sechste Abschluss trägt zum späten Zeitvergleich −7,96 USDT bei. Ein tatsächlich früher ausgelöster Stop hätte einen anderen Preis haben können.</p>
<p>Alle 11 Stop- und 6 Zielschwellen wurden in der jeweiligen Ausstiegskerze durch Trades bestätigt. Median von erster Berührung bis Kerzenempfang bei Stops 27,23 Minuten, bei Zielen 23,50 Minuten. Der verbleibende Abschluss war zeitgesteuert.</p>
<details><summary>Alle 18 WLD-Zeitfolgen · Tag und Uhrzeit im Dezember 2026</summary>""")
table('Nr.|Typ|Signal UTC|Berührung UTC|Empfang UTC|Abstand min',[(x['n'],x['reason'],utc(x['signal']),utc(x[x['reason']]) if x['reason']!='time' else '–',utc(x['exit_received']),num(x['lag_ms']/60000) if 'lag_ms' in x else '–') for x in w])
print("""</details><h2>ALGO 240 · Vier dokumentierte Signale</h2>
<p>Die unveränderte Regel ist an allen vier gebuchten Einstiegen mit den archivierten 15-Minuten-Kerzen nachvollziehbar. Hoch, Schluss und Volumen der jeweiligen Signalkerze stimmen mit den Einzelgeschäften überein. Das Programm verarbeitet die Eröffnung erst nach vollständiger Kerze und 90 Sekunden Puffer. Der Median bis zur Befehlszeile liegt bei 25,70 Minuten. Die Uhrzeit der erstmaligen Veröffentlichung ist damit nicht bewiesen.</p>""")
table('Nr.|Seite|Modell UTC|Aufruf UTC|Ergebnisausgabe UTC|Differenz s³',[(x['n'],x['leg'],utc(x['at']),utc(x['cmd']),utc(x['result']),num(x['process_ms']/1000,3)) for x in a['times']['algo']])
print('<p>³ Zeit zwischen beiden Logzeilen, keine Messung der Brokerlatenz.</p><h2>Funding · Belastung positiv, Gutschrift negativ</h2>')
table('Modell|Journal USDT|Nachrechnung|Bezugszeiten und ganze Kontrakte',[(k,*[num(x['funding'][f],6) for f in ('journal','rebuilt','mark_reference_lots')]) for k,x in b.items()])
print("""<p>Alle 25 Journalbuchungen sind mit den realisierten Raten rechnerisch nachvollziehbar. Die Gutschrift vom 26.12. um 16:00 UTC liegt vor dem späteren ALGO-Aufruf. Bei ALGO 480 fällt stattdessen der 27.12. um 00:00 UTC ins letzte Zeitfenster. Alle drei Funding-Rechnungen umfassen sämtliche Journalabschlüsse, auch den unvollständigen ALGO-480-Fall.</p>
<aside>Entscheidung · Keine Handelsfreigabe. Die vier ALGO-240-Fälle reichen für einen belastbaren Vorteil nicht aus. Historischer Gebührentarif, frühere Vertragsänderungen und tatsächliche Ausführungszeiten bleiben offen. M19.183 und die Sperre für 2027 bleiben unverändert.</aside>
<p><a href="https://www.okx.com/historical-data">OKX-Handelsarchiv</a> · <a href="https://www.okx.com/docs-v5/en/">OKX-Marktdaten und Funding</a> · Quellen und Prüfsummen im privaten Paket.</p></html>""")
