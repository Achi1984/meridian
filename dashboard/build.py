"""Assemble the protected dashboard from the two reviewed UI sources."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
folder=root/'dashboard'
shell=(root/'v11/index.html').read_text()
lab=(root/'v12/index.html').read_text()
def change(old,new):
    global shell
    if shell.count(old)!=1:
        raise ValueError('Check V11 integration point '+old[:60])
    shell=shell.replace(old,new)
change('<head>','<head>\n  <base href="../v11/">')
change('href="#app-main"','href="../dashboard/#app-main"')
change('<title>MERIDIAN 11 — Next Generation · Entwurf</title>','<title>Meridian · Dashboard</title>')
change('</head>','<link rel="stylesheet" href="../dashboard/dashboard.css">\n</head>')
change('MERIDIAN · LESEZUGANG','<div class="gateway" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>MERIDIAN')
change('>Meridian öffnen</h1>','>Dashboard öffnen</h1>')
change('Gib dein Meridian-Passwort ein. Der Zugang wird vorübergehend im Arbeitsspeicher gehalten und nach 15 Minuten gesperrt.','Depot, Bots, Strategien und Labor mit einem Zugang. Nach 15 Minuten wird die Ansicht gesperrt.')
change('Asset-Watch-Freigabelinks gelten nur für Bots und können die App nicht öffnen.','Verwende das bisherige V11-Passwort.')
change('<span aria-label="Version 11">11</span><small>NEXT GENERATION</small>','<span>◈</span>')
change('11 · Vorschau B20.11<small>Versionsverlauf ▾</small>','Versionen ▾')
change('<h1 id="command-heading">Command</h1>','<h1 id="command-heading">Übersicht</h1>')
change('<h1 id="strategies-heading">Strategien</h1>', '''<h1 id="strategies-heading">Strategien</h1>
      <div class="paper-web-links">
        <a href="../mobile-m1/#me1">ME1 · Monatsende ↗</a>
        <a href="../mobile-m1/#archiv">Archiv · Endstände ↗</a>
      </div>''')
change('<a class="command-open-strategies" href="../v12/">V12 · Strategielabor öffnen</a>','')
change('      <section id="command-portfolio"', '''      <a id="market126" class="market-pulse" href="https://github.com/Achi1984/meridian/blob/v12-market126/Dashboard.md" target="_blank" rel="noopener noreferrer">
        <span class="topline"><span>Marktbarometer</span><span>Zum Tagesbericht ↗</span></span>
        <small>BTC und Altcoins · Marktbreite · Frühe Erholung</small>
      </a>
      <button class="market-pulse" id="market-pulse" type="button">
        <span class="topline"><span>Marktabdeckung</span><span>Zum Labor →</span></span>
        <span class="counts" hidden><span><b id="fresh-count"></b> aktuell</span><span><b id="stale-count"></b> veraltet</span></span>
        <span class="bar" hidden><i></i></span>
        <small id="market-stamp">Bericht wird geladen …</small>
      </button>
      <section id="command-portfolio"''')
change('  </main>', '''    <section id="view-lab" class="view" aria-labelledby="lab-heading" hidden>
      <h1 id="lab-heading">Strategielabor</h1>
      <div id="lab-root"></div>
    </section>
  </main>''')
for old,new in [('COMMAND','Start'),('DEPOT','Depot'),('BOTS','Bots'),('STRATEGIEN','Strategien')]:
    change('<span>'+old+'</span></button>','<span>'+new+'</span></button>')
change('  </nav>','''    <button type="button" data-v="lab" aria-controls="view-lab"><span class="nav-icon" aria-hidden="true">⌁</span><span>Labor</span></button>
  </nav>''')
css=lab.split('<style>')[1].split('</style>')[0].replace(':root{',':host{').replace('body{',':host{')
css+='''
:host{display:block;background:transparent}main{width:100%;padding:0}header{justify-content:flex-start}
.actions{display:grid;grid-template-columns:1fr 1fr;width:100%}.actions>*{justify-content:center}
section{margin:18px 0}h2{font-size:1.04rem}td,th{overflow-wrap:anywhere}
@media(min-width:851px){table{table-layout:fixed}td,th{padding:10px 5px}}
'''
body=lab.split('<main>')[1].split('</main>')[0]
body=body.replace('<div class="brand">MERIDIAN <b>V12</b></div>','').replace('<a class="navlink" href="../v11/">← V11</a>','').replace('<h1>Strategielabor</h1>','')
body=body.replace('Strategievergleich · Nur Simulation, keine Orders.','Simulationen in USDT · getrennt vom Depot und von Paperkonten.')
js=lab.split('<script>')[1].split('</script>')[0]
js=js.replace('document.getElementById(id)','shadow.getElementById(id)').replace('document.querySelector(', 'shadow.querySelector(')
# Fail the build rather than silently dropping controls after upstream changes.
def inject(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError('Check laboratory integration point '+anchor)
    return source.replace(anchor, replacement)

body=inject(body,'<p id="summary"', """<div class="variant-filter">
<input type="search" id="variant-search" aria-label="Variante suchen" placeholder="Variante suchen" autocomplete="off" spellcheck="false">
<button id="variant-clear" type="button" hidden>Löschen</button>
</div>
<section id="variant-comparison" aria-labelledby="variant-title" hidden>
<div><h3 id="variant-title"></h3><button type="button" id="variant-close">Schließen</button></div>
<div id="variant-list"></div>
</section>
<p id="summary" """)
css+=(folder/'lab-compare.css').read_text()
js=inject(js,'function draw(){',(folder/'lab-compare.js').read_text()+'\nfunction draw(){\n showComparison();')
js=inject(js,'const subset=rows.filter(r=>r.phase===phase);',
          'const activeRows=rows.filter(r=>r.phase===phase); const subset=activeRows.filter(matchesVariant);')
js=inject(js,"(subset.length?subset.length+' Varianten':'Keine Ergebnisse verfügbar')",
          """(search.value.trim() ? subset.length+' von '+activeRows.length+' Varianten' :
          (subset.length?subset.length+' Varianten':'Keine Ergebnisse verfügbar'))""")
js=inject(js,'cell.dataset.label=headers[i];','cell.dataset.label=headers[i]; if(i===0)compareButton(cell,r.variant);')
js=js.replace('lastReport=report;', '''lastReport=report;
 const valid=[s.fresh,s.stale,s.ranked].every(n=>Number.isSafeInteger(n)&&n>=0)&&s.fresh+s.stale===s.ranked&&s.ranked>0;
 pulse.querySelector('.counts').hidden=!valid;
 pulse.querySelector('.bar').hidden=!valid;
 pulse.querySelector('#fresh-count').textContent=fmt(s.fresh);
 pulse.querySelector('#stale-count').textContent=fmt(s.stale);
 pulse.querySelector('.bar i').style.width=(valid?100*s.fresh/s.ranked:0)+'%';''')
js=js.replace("el('notice').dataset.state=state;", """el('notice').dataset.state=state;
 const at=lastReport?.as_of;
 pulse.querySelector('small').textContent=message+(at?' · '+new Date(at).toLocaleString('de-AT',{timeZone:'Europe/Vienna',dateStyle:'short',timeStyle:'short'}):'');""")
js=js[:js.index('\nloadOnline();')]+'''
function sync(){
 const visible=!document.hidden&&!app.hidden&&access.isUnlocked();
 if(!visible){
   if(busy){selection++;pendingController?.abort();busy=false;el('refresh').disabled=false}
   return;
 }
 if(!busy&&source==='online')loadOnline();
}
function reset(){
 selection++;pendingController?.abort();busy=false;el('refresh').disabled=false;
 lastReport=null;rows=[];source='online';el('data').hidden=true;
 search.value='';clearComparison();el('summary').textContent='';
 shadow.querySelector('tbody').replaceChildren();el('file').value='';
 pulse.querySelector('.counts').hidden=true;pulse.querySelector('.bar').hidden=true;
 notice('Bericht wird geladen …','loading');
}
access.subscribe(state=>{if(state.status==='locked')reset()});
new MutationObserver(sync).observe(app,{attributes:true,attributeFilter:['hidden']});
setInterval(sync,60000);
document.addEventListener('visibilitychange',sync);
sync();
'''
module='''
import {appAccess as access} from './app-access.js?v=B20-M11-FIX11';
const app=document.getElementById('app');
const pulse=document.getElementById('market-pulse');
pulse.onclick=()=>document.querySelector('#nav [data-v="lab"]').click();
const shadow=document.getElementById('lab-root').attachShadow({mode:'open'});
shadow.append(document.getElementById('lab-content').content.cloneNode(true));
'''
module+=(folder/'phone.js').read_text()
# Results first; retain every diagnostic, including data quality warnings.
quality=body[body.index('<section aria-label="Datenqualität">'):body.index('</section>')+10]
body=body.replace(quality,'').replace('<section><h2>Versuchsdetails',quality+'<section><h2>Versuchsdetails')
css+="""
@media(max-width:850px){
 main>p,section p{font-size:14px;line-height:1.4}
 main>p{margin:5px 0}
 header{padding-bottom:6px}
 #notice{padding:6px 9px;margin:7px 0;font-size:13px}
 #data>.flex{gap:3px 12px;font-size:14px}
 section{margin:12px 0}
 .controls{gap:6px;margin-top:8px}
 .controls label{display:grid;grid-template-columns:74px minmax(0,1fr);align-items:center;font-size:13px}
 .controls select{min-width:0;padding:6px;font-size:16px}
 #summary{margin:8px 0}
 #results tr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));margin-bottom:9px}
 #results td{padding:6px 8px;line-height:1.35;text-align:left;font-size:14px}
 #results td:before{font-size:12px;margin-bottom:2px}
 #results td:first-child{grid-area:1/1/2/3;font-size:17px;align-self:stretch;display:flex;align-items:center}
 #results td:nth-child(3){grid-area:1/3/2/4;text-align:right;font-size:17px;border-bottom:1px solid var(--line)}
 #results td:nth-child(2){grid-area:2/1}
 #results td:nth-child(5){grid-area:2/2}
 #results td:nth-child(6){grid-area:2/3}
 #results td:nth-child(4){grid-column:1/-1;display:flex;align-items:center;justify-content:space-between}
 #results td:nth-child(4):before{max-width:70%}
 #results td:last-child{font-size:13px}
 #results td:last-child:before{display:inline;content:'Status · '}
}
@media(max-width:360px){.controls label{grid-template-columns:1fr}#results td{padding-inline:6px}}
"""
change('</body>', '<template id="lab-content"><style>'+css+'</style><main>'+body+'</main></template>\n<script type="module">'+module+js+'</script>\n</body>')
target=folder/'index.html'
if '--check' in sys.argv:
    assert target.read_text()==shell, 'Rebuild with python dashboard/build.py'
else:
    target.write_text(shell)
