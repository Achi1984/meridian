from review import run
from html import escape
from datetime import datetime,timezone

def num(x):
    return f'{x:.2f}'.replace('.',',')

def name(b):
    return b.replace('v12-algo-','ALGO ').replace('paper','60')

def table(headers,rows):
    print('<div><table><thead><tr>'+''.join('<th>'+escape(x)+'</th>' for x in headers.split('|'))+'</tr></thead><tbody>')
    for row in rows:
        print('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>')
    print('</tbody></table></div>')

a=run()
print("""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meridian · ECO11–15</title><style>
body{max-width:900px;margin:3rem auto;padding:0 16px;font:16px/1.5 system-ui;color:#162f43}
strong,summary{color:#006556}h1{line-height:1.13}h2{margin-top:2rem;font-size:1.24rem}div{overflow:auto}
table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}td,th{padding:.55rem;text-align:right}
td:first-child,th:first-child{text-align:left}th{background:#16334b;color:white}tr:nth-child(even){background:#edf5f5}
aside{padding:1rem;background:#fff2de;border-left:4px solid #c46c13}summary{cursor:pointer;padding:10px 0}
</style><strong>MERIDIAN　/　ECO11–15　·　27.12.2026</strong>
<h1>Welcher Preis war erreichbar?</h1>
<aside><b>0 von 36 Abschlüssen vollständig belegt.</b> Alle fünf Modelle bleiben gesperrt. Kein Einstieg und Ausstieg als Paar mit zeitgerechter Tiefe dokumentiert. Keine Aussage über die Höhe des tatsächlichen Gewinns.</aside>
<h2>Wie viel Preisspielraum bleibt?</h2>
<p>Je Modell in USDT. Der Puffer ist der zusätzliche gleichmäßige Nachteil auf den gehandelten Wert beider Seiten bis zum Nullergebnis. 1 bp entspricht 0,01 %. Die Zahl in der zweiten Spalte zeigt positive Abschlüsse im Verhältnis zu allen Abschlüssen.</p>""")
table('Modell|Positiv|Netto|Stress|Puffer bp|Stress bp',[(name(b),f"{x['profitable']}/{x['n']}",*[num(x[k]) for k in ('model','stress','additional_bp','stress_additional_bp')]) for b,x in a['books'].items()])
print("""<p>Stress verdoppelt Gebühren, ausgewiesene Slippage und je Handel gezahltes Funding. Gutschriften bleiben einfach. ALGO hat keine gesonderte Slippagebuchung. Bei WLD sind bereits 5 bp je Seite einkalkuliert. Steuern, Infrastruktur und Arbeitszeit bleiben offen. Die vier ALGO-Konten teilen sich sechs Einstiegszeitpunkte. Ihre Gewinne dürfen nicht als unabhängige Bestätigung gezählt werden.</p>
<h2>Zeitliche Prüfung</h2><p>Alle 18 ALGO-Befehlszeilen liegen nach dem Ende der jeweiligen Einstiegskerze. Bei WLD lagen 18 Signale nach dem Modellstart. Am 16.12. kam das 00:00-Signal erst um 00:35:24 UTC an. Beim 16:30-Einstieg bleibt offen, ob der Stop vor dem Signal um 16:42:24 berührt wurde. Die Zeitdifferenzen messen keine Brokerlatenz.</p>""")
for b in a['books']:
    print('<details><summary>'+name(b)+' · Einzelbelege in UTC</summary>')
    table('Start Dezember|Job bzw. Signal|Ende¹|Beleg Ende|Modell USDT|Puffer bp',[(r['start_utc'][8:16],r['seen_utc'][8:19],r['end_exclusive_utc'][8:16],r['exit_evidence_utc'][8:19],num(r['model']),num(r['additional_bp'])) for r in a['records'] if r['book']==b])
    print('</details>')
print('<p>¹ Tag und Uhrzeit. Bei WLD markiert das Ende den Schluss der Ausstiegskerze. Bei ALGO ist es der modellierte Ausstieg. Ein Puffer von null bedeutet bereits kein positives Netto.</p><h2>Offene Positionen der 25 zentralen Konten</h2>')
p=a['positions']
table('Konto|Markt|UTC am 27.12.|Einstieg USDT|Marktwert USDT',[(r['account'],r['asset'],datetime.fromtimestamp(r['observed']/1000,timezone.utc).strftime('%H:%M:%S'),num(r['entry']),num(r['mark'])) for r in p['records']])
print(f"""<p>Sieben Positionen mit insgesamt {num(p['entry'])} USDT Einstiegsnominal und {num(p['mark'])} USDT Bruttomarktwert bei unterschiedlichen Zeitständen. MR08 und MR09 führen denselben H-Short. Beide zählen im Brutto. Keine Aussage zur erforderlichen Margin. Für die weiteren 40 Vergleichszeilen fehlt eine einheitliche Positionshistorie.</p>
<p>Der frühere Höchststand von 4.100 USDT in den fünf Fokusmodellen ist separat zu betrachten. Die Werte werden nicht addiert.</p>
<h2>Entscheidung</h2><p>Keine Kapitalfreigabe. Benötigt werden belegter Signalempfang, lückenlose Buchsequenzen bis nach Ankunft, ausreichende Menge, bestätigte Kosten und unabhängige Abnahme. Keine rückwirkende Preisergänzung. Die synthetische Prüfung erfasst keine Kurse. M19.183 und 2027 bleiben gesperrt.</p></html>""")
