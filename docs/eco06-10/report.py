"""Private offline rendering for the single, pinned operational snapshot."""
from pathlib import Path
from statistics import median
import sys
from evidence import collect
from gates import assess
from depth import check

def fmt(v):
    return f'{v:.2f}'.replace('.',',')

def tab(cols,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in cols.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in r)+'</tr>' for r in rows)+'</tbody></table></div>'

def name(k):
    return k.replace('v12-algo-paper','ALGO 60').replace('v12-algo-','ALGO ')

def render(root,src):
    rows,proof=collect(root,src)
    checks=assess(rows)
    check(all(v['technical']=='BLOCKED' for v in checks.values()),'report incompatible')
    check((proof['count'],proof['matched_books'],proof['peak_all'])==(36,0,4100),'snapshot changed')
    doc=['''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Meridian · ECO06–10</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f5f6;color:#122e41;font:16px/1.53 system-ui,sans-serif}main{max-width:1080px;margin:auto;padding:18px}header{background:#102e40;color:white;border-radius:14px;padding:clamp(18px,4vw,42px)}h1{font-size:clamp(27px,4vw,44px);line-height:1.13;letter-spacing:-.03em}header small{color:#8ce0cb;font-weight:650}h2{font-size:22px;margin-top:30px;border-top:1px solid #bbcdd0;padding-top:18px}p{max-width:890px}.scroll{overflow:auto;max-height:68vh;background:white;border-radius:10px}table{width:100%;border-spacing:0;font-size:14px;text-align:right}td,th{padding:10px;border-bottom:1px solid #dfe9ea;white-space:nowrap}th{position:sticky;top:0;background:#204555;color:white;z-index:2}tbody tr:nth-child(even){background:#f8fafa}td:first-child{position:sticky;left:0;background:#e8f0f2;font-weight:600;text-align:left}a{color:#00665d}.figures{display:flex;gap:25px;flex-wrap:wrap}.figures b{display:block;color:#a6e8d9;font-size:26px}.bar{height:9px;width:120px;background:#e2edef}.bar i{display:block;height:100%;background:#00887e}.note{border-left:4px solid #cf8332;padding:10px;background:#fff7e9}select{font:inherit;padding:8px;margin-bottom:12px}@media(max-width:600px){main{padding:10px}h2{font-size:19px}}
</style><main><header><small>MERIDIAN　 /　27.12.2026　 /　ECO06–10</small><h1>Waren die Modellkurse erreichbar?</h1><p>Für keinen der 36 Abschlüsse ist ein zeitgleicher Ausführungspreis für die gesamte Menge belegt. Der tatsächliche Nettogewinn bleibt unbekannt.</p>
<div class="figures"><div><b>0 / 36</b>vollständige Preisbelege</div><div><b>4.000 USDT</b>maximales ALGO-Nominal</div><div><b>5 / 5</b>Modelle gesperrt</div></div></header>
<h2>01 · Zeit zwischen Modell und Beleg</h2><p>Minuten, Median je Modell. ALGO misst den protokollierten Aufruf des Simulationsprogramms. WLD misst die Erfassung des Signals. Beim WLD-Ausstieg zählt die Zeit vom Ende der Ausstiegskerze bis zum Erhalt ihrer Daten. Die Messpunkte beschreiben verschiedene Vorgänge.</p>''']
    add=doc.append
    table=[]
    for k in ('v12-algo-paper','v12-algo-120','v12-algo-240','v12-algo-480','WLD'):
        rr=[r for r in rows if r['book']==k]
        x=median(r['delay_ms'] for r in rr)/60000
        y=median(r['exit_delay_ms'] for r in rr)/60000
        table.append([name(k),len(rr),fmt(x),'<div class="bar"><i style="width:'+str(x/30*100)+'%"></i></div>',fmt(y),'Gesperrt'])
    add(tab('Konto|Abschlüsse|Einstieg|Skala bis 30 min|Ausstieg|Abnahme',table))
    add('''<p class="note">Ein WLD-Short wurde in der Einstiegskerze ausgestoppt. Das Signal wurde 12,41 Minuten nach deren Beginn erfasst. Ob der Stop bereits davor berührt wurde, ist unbekannt. Für die zeitliche Reihenfolge fehlen Einzelkurse.</p>
<h2>02 · Gemeinsame Belastung</h2><p>18 ALGO-Einstiege verteilen sich auf sechs Zeitpunkte. Am 22.12. um 09:30 UTC lagen vier ALGO-Longs zu je 1.000 USDT und ein WLD-Long zu 100 USDT im Modell gleichzeitig vor. Die fünf Konten sind virtuell und getrennt. Das gemeinsame Nominal ist eine Risikokennzahl, keine Vorgabe für Margin oder verfügbares Kapital.</p>''')
    add('<p>Mindestens zwei ALGO-Positionen waren während insgesamt <b>'+str(int(proof['overlap_minutes']))+' Minuten</b> gleichzeitig offen. Bei gleichem Zeitstempel wird zuerst geschlossen. WLD zählt konservativ bis zum Ende der Ausstiegskerze. Die tatsächliche Haltedauer innerhalb der Kerze bleibt offen.</p>')
    add('''<h2>03 · Technische und wirtschaftliche Abnahme</h2><p>Für ALGO fehlt der gesonderte Signalempfang. Bei WLD wurden alle 18 Signale später erfasst als die angesetzten Einstiege. Bei beiden fehlen zeitgleiche Orderbücher mit ausreichender Tiefe, nachgewiesene Ausführungen und reale Gesamtkosten. Marktpreise werden weder zurückgerechnet noch durch spätere Kerzen ersetzt.</p>
<p>Eine gesonderte künstliche Probe prüft Zeitfolge, Kauf über die Briefseite, Verkauf über die Geldseite, Teilmengen, Gebühren und Funding. Die Probe erteilt keine Freigabe. Die wirtschaftlichen Mindestanforderungen bleiben bestehen. Keine Regeländerung, kein Eingriff in Bots, keine Freigabe für 2027.</p>
<h2>04 · Einzelbelege</h2><p>Alle Zeiten in UTC. Bei ALGO führen die Links zu den jeweiligen GitHub-Jobs. Für WLD dient das fixierte Journal im privaten Paket als Beleg. Kein Wert in dieser Tabelle ist ein gemessener Preisverlust.</p>
<label>Konto <select onchange="for(let r of document.querySelectorAll('#legs tbody tr'))r.hidden=this.value!='Alle' &amp;&amp; r.cells[0].textContent!=this.value"><option>Alle</option>'''+''.join('<option>'+r[0]+'</option>' for r in table)+'</select></label><div id="legs">')
    def job(ref):
        return '<a href="https://github.com/Achi1984/meridian/actions/runs/'+ref.replace('/','/job/')+'">Job ↗</a>' if ref else 'Journal'
    add(tab('Konto|Seite|Modellstart UTC|Erfasst / Job UTC|Verzug min|Einstieg|Ausstieg',[[name(r['book']),'Long' if r['side']==1 else 'Short',r['start_utc'][5:19].replace('T',' '),r['seen_utc'][5:19].replace('T',' '),fmt(r['delay_ms']/60000),job(r['entry_run_job']),job(r['exit_run_job'])] for r in rows]))
    add('</div><p>Stand aus ECO01–05. Fixierte Betriebsbelege vom Dezember 2026, keine Strategieentwicklung mit diesen Daten. Unbekannte Preise und Nettoergebnisse bleiben im CSV leer.</p></main></html>')
    return ''.join(doc)

if __name__=='__main__':print(render(Path(sys.argv[1]),Path(sys.argv[2])))
