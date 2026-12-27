from analysis35 import calculate
from html import escape
import json,csv,sys
def n(x,d=2):
    return f'{x:.{d}f}'.replace('.',',') if x is not None else 'offen'
def table(headers,rows):
    print('<div><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in headers.split('|'))+'</tr></thead><tbody>')
    for row in rows:
        print('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row)+'</tr>')
    print('</tbody></table></div>')
a=calculate()
if len(sys.argv)>1:
    with open(sys.argv[1],'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(a['legs'][0]))
        w.writeheader()
        w.writerows(a['legs'])
print("""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meridian · ECO31–35</title><style>
body{max-width:970px;margin:2.2rem auto;padding:0 16px;font:16px/1.53 system-ui;color:#172e42}
strong,summary,a{color:#006556}h1{line-height:1.13}h2{margin-top:2rem;font-size:1.24rem}div{overflow:auto}
table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}td,th{padding:.52rem;text-align:right}
td:first-child,th:first-child{text-align:left}th{background:#16334b;color:white}tr:nth-child(even){background:#edf5f5}
aside{padding:1rem;background:#fff2de;border-left:4px solid #c46c13}summary{cursor:pointer;padding:10px 0}
</style><strong>MERIDIAN　/　ECO31–35　·　27.12.2026</strong>
<h1>Was die historischen Orderbücher zeigen</h1>
<aside><b>Alle 44 Handelsseiten sind im Archiv abgedeckt. Beide Strategien bleiben gesperrt.</b> Der letzte sichtbare Buchstand vor jedem Zeitbeleg lässt sich rekonstruieren. Orderankunft, Ausführungen und tatsächlicher Gewinn bleiben offen.</aside>
<h2>Vergleich für dieselben Abschlüsse · USDT</h2>""")
table('Modell|Abschlüsse|Paper|L2-Rechnung|Kostenstress|Differenz L2 zu Paper',[(k,v['n'],n(v['model']),n(v['proxy']),n(v['stress']),n(v['proxy']-v['model'])) for k,v in a['totals'].items()])
print("""<p>ALGO 240 umfasst vier Abschlüsse. Bei WLD sind 17 der 18 Abschlüsse vergleichbar. Am 16.12. um 16:30 UTC fiel der Stop in die Einstiegskerze. Vorgang 6 bleibt aus beiden Summen ausgeschlossen. Alle 18 WLD-Buchungen zusammen ergeben im Paperjournal +11,51 USDT.</p>
<p>ALGO wird am protokollierten Programmaufruf bewertet. WLD wird bei Signalempfang und beim Eingang der vollständigen Ausstiegskerze bewertet. Die Stop- und Zielpreise zu einem früheren Zeitpunkt können erheblich abweichen. Die Differenz zur Paperrechnung enthält diese Zeitverschiebung und die Mengenrundung. Sie ist kein Maß für reine Slippage.</p>
<h2>Markttiefe und Zeitabstand</h2>""")
table('Instrument|Seiten|Mehrere Stufen|Alter in ms|Median bp¹|Maximum bp¹',[(k,len([x for x in a['legs'] if x['symbol']==k]),v['multi'],str(v['min_age'])+'–'+str(v['max_age']),n(v['cost_bp']),n(v['worst'])) for k,v in a['totals'].items()])
print("""<p>¹ Nachteil des mengengewichteten Preises gegenüber der gleichzeitigen Buchmitte vor Gebühren. 1 bp entspricht 0,01 %. Das Alter misst den Abstand zur letzten Archivmeldung. Es misst keine Orderlatenz.</p>
<p>16 Tagesdateien mit 36.009.983 Meldungen, 14 UTC-Tage und 40 verschiedene Zeitpunkte. Vier WLD-Paare haben identische Zeitstempel. Die Rechnung verarbeitet jeweils zuerst den Ausstieg und zieht benutztes Volumen ab. Die echte Reihenfolge ist offen. Zwei getrennte Implementierungen stimmen bei den 40 besten Kurs- und Mengenpaaren sowie allen 44 Nominalwerten überein.</p>""")
for s in ('ALGO','WLD'):
    print('<details><summary>'+s+' · Einzelabschlüsse in USDT</summary>')
    table('Nr.|Paper|L2-Rechnung|Stress|Gleiche Zeit mit anderer Seite',[(x['n'],n(x['model']),n(x['proxy']),n(x['stress']),'ja' if x['shared'] else '–') for x in a['pairs'] if x['symbol']==s])
    print('</details><details><summary>'+s+' · Einzelne Buchstände im Dezember 2026</summary>')
    table('Nr.|Seite|Tag · UTC|Alter ms|Geld|Brief|Kontrakte|Stufen|Ø Preis|Nachteil bp',[(x['n'],'Ein' if x['leg']=='entry' else 'Aus',x['ref'][8:23].replace('T',' · '),x['age_ms'],n(x['bid'],5),n(x['ask'],5),x['lots'],x['levels'],n(x['vwap'],7),n(x['mid_bp'])) for x in a['legs'] if x['symbol']==s])
    print('</details>')
print("""<h2>Annahmen und Grenzen</h2>
<ul><li>Referenzmengen aus dem Journal auf ganze Kontrakte abgerundet. Ein Kontrakt entspricht nach dem abgerufenen Stand 10 ALGO oder 1 WLD. Historische Gültigkeit für jeden Tag offen.</li>
<li>Gebührenannahmen aus dem Modell je Seite von 7 bp für ALGO und 8 bp für WLD. Berechnung auf das gehandelte Nominal. Der Preis aus der sichtbaren Tiefe ersetzt den bisherigen Preisabschlag. Funding wird proportional zur Menge aus dem Journal übertragen. Änderungen durch verschobene Zahlungszeitpunkte bleiben offen.</li>
<li>Stress verdoppelt Gebühren, sichtbaren Preisnachteil zur Mitte und negative Funding-Salden pro Abschluss. Gutschriften bleiben einfach. Keine Berücksichtigung von Fixkosten, Arbeitszeit oder Steuern.</li>
<li>Keine lückenlose Sequenznummer im Tagesformat. Prüfsummen belegen die Konsistenz der lokalen Kopien. Die Rekonstruktion unterstellt sofortigen Zugriff auf das sichtbare Volumen. Keine Gewähr für einen Fill.</li></ul>
<h2>Entscheidung</h2><p>ALGO 240 für die unabhängige Prüfung priorisieren. WLD bleibt wegen der Ausstiegszeitpunkte offen. Kein Kapitalwechsel und keine Parameteranpassung. M19.183 und 2027 bleiben gesperrt.</p>
<p><a href="https://www.okx.com/historical-data">OKX · Originalarchiv</a> · <a href="https://www.okx.com/docs-v5/en/">OKX · Instrumentdefinitionen</a> · Originaladressen und SHA-256 im privaten Manifest.</p></html>""")
