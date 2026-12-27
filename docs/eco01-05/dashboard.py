"""Static private report, no external scripts, live requests or updates."""
from audit import review
from pathlib import Path
from datetime import datetime,timezone
from html import escape
import sys

def fmt(v,n=2):
    if v in ('',None):return '–'
    return f"{float(str(v).replace(',','.')):,.{n}f}".replace(',',' ').replace('.',',')

def short(n):return n.replace('v12-algo-paper','ALGO 60').replace('v12-algo-','ALGO ')

def table(head,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in head.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in r)+'</tr>' for r in rows)+'</tbody></table></div>'

def render(root):
    d=review(root)
    a=d['central']
    out=['''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Meridian · ECO01–05</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f6f7;color:#132f43;font:16px/1.53 system-ui,sans-serif}main{max-width:1160px;margin:auto;padding:18px}header{background:#102e40;color:white;border-radius:16px;padding:clamp(18px,4vw,48px)}h1{font-size:clamp(26px,4vw,46px);line-height:1.13;letter-spacing:-.03em}header small{color:#8ce0cb;font-weight:650;letter-spacing:1px}h2{font-size:23px;margin:34px 0 12px;border-top:1px solid #bbcdd0;padding-top:20px}p{max-width:900px}.scroll{overflow:auto;max-height:68vh;background:white;border-radius:10px}table{width:100%;border-spacing:0;font-size:14px;text-align:right}td,th{padding:10px 12px;border-bottom:1px solid #dfe9ea;white-space:nowrap}th{position:sticky;top:0;background:#204555;color:white;z-index:2}tbody tr:nth-child(even){background:#f8fafa}td:first-child{position:sticky;left:0;background:#e8f0f2;font-weight:600;max-width:200px;white-space:normal;overflow-wrap:anywhere;text-align:left}a,summary{color:#00665d}summary{cursor:pointer;font-weight:bold;padding:10px 0}input{font:inherit;padding:9px;border:1px solid #94adb1;border-radius:8px;width:100%;margin-bottom:10px}.inputs{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}label{font-size:14px;font-weight:bold}.figures{display:flex;gap:22px;flex-wrap:wrap}.figures b{display:block;color:#a6e8d9;font-size:25px} @media(max-width:600px){main{padding:12px}td:first-child{max-width:124px}h2{font-size:20px}.figures{gap:12px}} 
</style><main><header><small>MERIDIAN　 /　27.12.2026　 /　ECO01–05</small><h1>Was bleibt nach den Kosten?</h1><p>ALGO und WLD verdienen im Modell. Für keinen der hier geprüften Einstiege ist ein tatsächlich erreichbarer Preis zum Modellzeitpunkt belegt. Keine Kapitalfreigabe.</p>
<div class="figures"><div><b>18 → 6</b>ALGO-Abschlüsse → Zeitpunkte</div><div><b>25,70 min</b>ALGO 240 · Median bis Jobbefehl</div><div><b>14,04 min</b>WLD · Median bis Signalerfassung</div></div></header>
<h2>01 · Kosten der fünf Modellkonten</h2><p>USDT bei jeweils 1.000 Startkapital. Funding ist als Zahlungsstrom dargestellt, positiv bei Zufluss. Netto = Brutto − separat modellierte Slippage − Gebühren + Funding. ALGO hat keine gesonderte Slippageposition. Ihre tatsächliche Höhe bleibt offen.</p>''']
    add=out.append
    focus=sorted(d['focus'].items(),key=lambda z:len(z[1]['fills']) if z[0]=='WLD' else -len(z[1]['fills']))
    add(table('Modell|Trades|Brutto|Gebühren|Slippage|Funding|Netto|Spielraum bp',
       [[short(k),len(v['fills']),fmt(v['gross']),fmt(v['fees']),fmt(v['slip']) if k=='WLD' else '–',fmt(v['flow'],4),fmt(v['net']),fmt(v['headroom_bp'])] for k,v in focus]))
    add('''<p>Spielraum in Basispunkten = Netto geteilt durch den gesamten gehandelten Ein- und Ausstiegswert × 10.000. Ein positiver Wert zeigt, welche zusätzliche gleichmäßige Belastung die bisherige Modellrechnung rechnerisch auf null bringen würde. Kein Kostenvoranschlag. Bei ALGO 60 ist das Ergebnis bereits negativ. Die WLD-Modellpreise enthalten die Slippage. Die Gegenrechnung ab diesen Preisen zieht nur Gebühren und Funding ab.</p>
<h2>02 · Ausführbarkeit</h2><p>ALGO misst die Differenz zwischen Modellzeit und protokolliertem Simulationsbefehl. WLD misst die Differenz zwischen Modellzeit und tatsächlicher Signalerfassung. Beides in Minuten. Die Messpunkte sind verschieden. Sie messen weder Brokerlatenz noch einen erreichbaren Alternativkurs.</p>''')
    add(table('Modell|Später / gesamt|Minimum|Median|Maximum',[[short(k),f"{v['late']} / {len(v['fills'])}",fmt(v['minimum']),fmt(v['median']),fmt(v['maximum'])] for k,v in focus]))
    add('<p>Ein WLD-Einstieg und der zugehörige Stop liegen im selben 30-Minuten-Balken. Ohne zeitlich aufgelöste Kurse ist der tatsächliche Verlauf nicht belegt. Für ALGO fehlen Empfangszeit und ausführbares Orderbuch. Keine hypothetischen Ersatzpreise eingesetzt.</p>')
    t=[]
    for k,v in focus:
        for x in v['fills']:
            run=x.get('run')
            url=f'https://github.com/Achi1984/meridian/actions/runs/{run}/job/{x["job"]}' if run else 'https://github.com/Achi1984/meridian/blob/paper-dashboard-data/wld-breakout-forward.json'
            t.append([short(k),datetime.fromtimestamp(x['t']/1000,timezone.utc).strftime('%d.%m. %H:%M'),fmt(x['lag']),fmt(x.get('exitlag')),fmt(x['fees'],4),fmt(x['flow'],4),fmt(x['net'],4),f'<a href="{url}">{run or "WLD"}</a>'])
    add('<details><summary>36 Modellabschlüsse mit Zeitbelegen</summary>'+table('Modell|Einstieg UTC|Verzug min|Ausstiegsjob min|Gebühr|Funding|Netto|Beleg ↗',t)+'</details>')
    add('<h2>03 · Überschneidungen</h2><p>Drei Einstiegszeiten sind allen vier ALGO-Konten gemeinsam. Sämtliche Einstiege von ALGO 480 liegen auch in ALGO 240. Die sechs verschiedenen Zeitpunkte sind eine Obergrenze für unterschiedliche Einstiegstermine. Ihre statistische Unabhängigkeit ist ungeklärt.</p>')
    add(table('Paar|Gemeinsam|Vereinigung|Anteil',[[short(x)+' / '+short(y),z,n,fmt(100*f,1)+' %'] for x,y,z,n,f in d['overlap']]))
    add('<p>Verglichen werden exakte UTC-Einstiege im selben Instrument. Die 40 zusätzlichen Vergleichszeilen reichen für eine vollständige Abhängigkeitsanalyse zwischen allen Strategien nicht aus. Keine Addition als unabhängige Rendite.</p>')
    add('<h2>04 · Prüfmethoden</h2><p>Nur künstliche Kontrollreihen. Stationärer Blockbootstrap, Hansen SPA und Romano–Wolf wurden mit 216 künstlichen Zeilen und 1.999 gemeinsamen Ziehungen geprüft. Die feinste Auflösung von 0,0005 reicht für die Hürde von 0,05 / 178 nicht aus. Kein statistisches Urteil über die Konten. 2027 bleibt gesperrt.</p>')
    add('<h2>05 · Konten und Kapitalbedarf</h2>')
    add(table('Gruppe|Anzahl|Gebühren / Kosten|Funding|Realisiert|Mit offenen Positionen',[[title,len(s),*[fmt(sum(r[k] for r in s)) for k in ('fees','funding','realized','net')]] for title,s in [('25 Modellkonten',list(a.values()))]]))
    add('<p>Kontrollsumme in USDT. 14 Journalabgleiche bei gleichem Saldo und gleicher Abschlusszahl, elf Kostenmeldungen aus dem Kontobericht. Darin können modellierte Ausstiegskosten enthalten sein. Überschneidungen und offene Positionen verhindern eine Interpretation als Portfolio. Bei MR ist die Vollständigkeit des Fundings ungeklärt. Die bekannten Kosten sind bereits in den Nettowerten berücksichtigt.</p>')
    add(table('Konto|Abschlüsse|Offen|Kosten|Funding|Realisiert|Gesamt|Belegart',[[escape(short(k)),v['closed'],v['opened'],fmt(v['fees'],3),fmt(v['funding'],4),fmt(v['realized']),fmt(v['net']),v['source']] for k,v in sorted(a.items(),key=lambda x:-x[1]['net'])]))
    add('<details><summary>40 weitere Vergleichszeilen und Datenlücken</summary><p>Quellangaben mit unterschiedlichen Vorzeichen beim Funding, keine Zusammenrechnung. 21 Zeilen weisen Kosten separat aus, 18 Funding. Auch Nullmeldungen zählen als Feld. Fehlende Beträge sind unbekannt. Ältere Stände sind keine aktuellen Betriebsnachweise.</p>')
    extra=[r for r in d['inventory'] if r[1] not in a]
    add(table('Konto|Gruppe|Stand UTC|Einheit|Start|Netto|%|Abschlüsse|Kosten|Funding Quelle|Grenze',[[escape(r[1]),escape(r[0][3:]),escape(r[2][:16]),escape(r[4]),fmt(r[5]),fmt(r[7]),fmt(r[8]),r[11] or '–',fmt(r[14],3),fmt(r[15],4),escape(r[17])] for r in extra])+'</details>')
    add('''<h2>Kostendeckung gegenüber der passiven Alternative</h2><p>Monatliche Annahmen in USD. Das Serverbudget ist eine Obergrenze. Zusätzliche KI- und Datenkosten sowie Arbeitszeit sind Szenarien. Vor Steuern, nach variablen Handelskosten. Vorhandene Abos nur mit ihrem zurechenbaren Anteil ansetzen. Kosten des Gesamtsystems nur einmal erfassen.</p>
<div class="inputs">'''+''.join(f'<label>{k}<input type="number" step="any" min="0" value="{v}" oninput="calc()"></label>' for k,v in [('Server',5),('KI und Daten',0),('Stunden pro Monat',2),('Wert je Stunde',25)])+'''</div><div id="calc">660 USD jährlich einschließlich Zeitwert. Bei 1.000 / 10.000 / 50.000 USD sind 66 / 6,60 / 1,32 % Mehrertrag nötig.</div>
<p>Keine Hochrechnung kurzfristiger Papererträge. Historische Entwicklung bis 30.11.2026. Dezember ausschließlich Betriebsauswertung. Keine Anbindung an Bots, Börsen oder Zeitpläne.</p></main>
<script>function calc(){let [s,a,h,t]=[...document.querySelectorAll('input')].map(e=>Math.max(0,Number(e.value)||0)),v=12*(s+a),w=v+12*h*t,f=x=>x.toLocaleString('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2});document.getElementById('calc').innerHTML='<b>'+f(w)+' USD im Jahr mit Zeitwert</b><div class="scroll"><table><tr><th>USD Kapital</th><th>Nur Ausgaben</th><th>Mit Zeitwert</th></tr>'+[1000,10000,50000].map(k=>'<tr><td>'+f(k)+'</td><td>'+f(v*100/k)+' %</td><td>'+f(w*100/k)+' %</td></tr>').join('')+'</table></div>'}calc()</script></html>''')
    return ''.join(out)

if __name__=='__main__':
    print(render(Path(sys.argv[1])))
