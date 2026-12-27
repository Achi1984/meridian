from reconcile import run
from capital19 import run as census
from html import escape
def n(x):
    return f'{x:.2f}'.replace('.',',')
def table(head,rows):
    print('<div><table><tr>'+''.join('<th>'+v+'</th>' for v in head.split('|'))+'</tr>')
    for row in rows:
        print('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row)+'</tr>')
    print('</table></div>')
d=run()
a,w=d['books'].values()
c=census()
print("""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meridian · ECO16–20</title><style>
body{max-width:850px;margin:2rem auto;padding:0 16px;font:16px/1.5 system-ui;color:#172e42}
strong,summary{color:#006556}h1{line-height:1.13}h2{margin-top:2rem;font-size:1.24rem}div{overflow:auto}
table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}td,th{padding:.52rem;text-align:right}
td:first-child,th:first-child{text-align:left}th{background:#16334b;color:white}tr:nth-child(even){background:#edf5f5}
aside{padding:1rem;background:#fff2de;border-left:4px solid #c46c13}summary{cursor:pointer;padding:10px 0}
</style><strong>MERIDIAN　/　ECO16–20　·　27.12.2026</strong>
<h1>Wann war der Einstieg möglich?</h1>
<aside><b>Für keinen der 22 Abschlüsse ist ein ausführbares Kurspaar belegt.</b> Die Modellbuchung lässt sich erklären. Die tatsächliche Nettorendite bleibt offen. Beide Kandidaten bleiben gesperrt.</aside>
<h2>ALGO 240 · Vier Einstiege und vier Ausstiege</h2>
<p>Der Code bewertet zum Eröffnungskurs. Erst 15 Minuten später ist dieser Balken abgeschlossen. Der Datenabruf lässt zusätzlich 90 Sekunden verstreichen. Der Modellkurs liegt damit mindestens 16½ Minuten vor der frühesten Verarbeitung in diesem Programm. Die Regel selbst verwendet für das Signal den vorherigen Balken. Die restliche Verzögerung lässt sich aus dem Protokoll nicht eindeutig dem Zeitplan oder der Warteschlange zurechnen.</p>""")
table('Dez. UTC|Seite|Modell|Befehlszeile|Differenz min|Über 16½ min|Ab Logstart s',
    [(r[t][:10],side,r[t][11:16],r[u][11:19],n(r[delay]/60000),n(r[k]['residual_ms']/60000),n(r[k]['first_log_to_command_ms']/1000))
     for r in a['rows'] for side,k,t,u,delay in [('Ein','entry','start_utc','seen_utc','delay_ms'),('Aus','exit','end_exclusive_utc','exit_evidence_utc','exit_delay_ms')]])
print("""<p>Die Befehlszeile belegt den protokollierten Aufruf. Der genaue Abruf und ein Brokerzeitpunkt fehlen. Am 26.12. lag der erste archivierte ALGO-Kurs um 19:46:05 UTC bereits 65,155 Sekunden nach dem Modellende und rund 26 Minuten vor dem protokollierten Aufruf. Der zweite um 20:16:04 UTC lag 243,676 Sekunden nach dem Aufruf. Keine durchgehende Sequenz, keine belegte Tiefe. Keiner wurde als Ausführung übernommen.</p>
<h2>WLD · 18 Signale</h2><p>17 Signale trafen während der modellierten Einstiegskerze ein, eines nach ihrem Schluss. Alle 18 Kerzen wurden erst nach ihrem Ende verarbeitet. Der Signalempfang und der Empfang der Einstiegskerze sind getrennt zu betrachten. Am 16.12. lag ein Stop im Einstiegsbalken. Ob er vor oder nach dem Signal erreicht wurde, bleibt offen.</p>""")
label=dict(stop='Stop',target='Ziel',time='Zeit')
table('Ausstieg|Anzahl|Median bis Empfang ab Kerzenschluss in min',[(label[k],v['n'],n(v['median_after_close_ms']/60000)) for k,v in w['exits'].items()])
print('<details><summary>Alle WLD-Zeitbelege im Dezember 2026 in UTC</summary>')
table('Tag|Modell|Signal|Einstiegskerze empfangen|Ausstieg|Empfang Ausstieg',[(r['start_utc'][8:10],r['start_utc'][11:16],r['seen_utc'][8:19],r['bar_received'][8:19],label[r['reason_exit']],r['exit_evidence_utc'][8:19]) for r in w['rows']])
print('</details><h2>Wirtschaftliche Schwelle</h2>')
table('Kandidat|Netto USDT|Stress USDT|Monatsbudget¹',[(b,n(r['model']),n(r['stress']),n(r['monthly_once'])) for b,r in [('ALGO 240',a),('WLD',w)]])
print("""<p>¹ Nur falls das gesamte Stressresultat einmal im Jahr anfällt und sonst weder Gewinn noch Verlust entsteht. Keine Jahresprognose. Gebühren, gebuchte Slippage und je Abschluss negative Fundingsalden verdoppelt. ALGO enthält keinen eigenen Slippageposten. Zusätzliche Ausführungskosten sind offen.</p>
<p>Erforderlicher jährlicher Mehrertrag allein für Fixkosten in einer einheitlichen Rechnungswährung. Szenario A mit 5 pro Monat für Hosting. Szenario B zusätzlich eine Stunde pro Monat zu 20. Das sind Annahmen. Tatsächliche Rechnungen und Steuerbasis fehlen. Gemeinsame Fixkosten nur einmal ansetzen.</p>""")
table('Kapital|A · 60 pro Jahr|B · 300 pro Jahr',[(k,n(v[1]['required_pct'])+' %',n(v[2]['required_pct'])+' %') for k,v in d['scenarios'].items()])
print("""<p>Zusätzliche jährliche KI-, Daten- und sonstige Kosten erhöhen die benötigte Rendite um 100 × Zusatzkosten ÷ Kapital in Prozentpunkten. Bei bereits gedeckten Fixkosten zählt für die Einzelentscheidung nur der zusätzliche Aufwand.</p>
<h2>Kapitalbindung</h2>""")
table('Gruppe|Zeilen|Ohne Position|Mit Position|Unbekannt|Meldungen',[(b,r['rows'],r['flat'],r['occupied'],r['unknown'],r['reported_positions']) for b,r in [('Zentral',c['central']),('Weitere',c['other'])]])
print('<p>Ungeklärt bleiben '+escape(', '.join(c['unknown_accounts']))+'. H, PUMP und BTC erscheinen mehrfach. Aus zeitversetzten Modellkonten lässt sich keine gemeinsame Margin ableiten.</p>')
print("""<h2>Abnahme</h2><p>Zwei lokale Rechnungen ab Journalen bestätigen Zeitgruppen und Modellkosten. Die externe Prüfung bleibt offen. Erst ein zeitlich belegtes, ausreichend tiefes Orderbuch je Seite, bestätigte Kosten und die unveränderten statistischen Nachweise erlauben eine Neubewertung. Keine Aktivierung. M19.183 eingefroren, 2027 gesperrt.</p></html>""")
