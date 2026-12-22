import {DEPOT_WINDOWS} from './depot-history-model.js?v=B20-M11-FIX11';
export function createDepotHistoryView(root,{onRange,pionexOnly=false}={}){
  const money=x=>pionexOnly?new Intl.NumberFormat('de-DE',{minimumFractionDigits:2,maximumFractionDigits:2}).format(x)+' USD/USDT':new Intl.NumberFormat('de-DE',{style:'currency',currency:'USD'}).format(x);
  const name=pionexOnly?'Pionex-Verlauf':'Depotverlauf';
  const d=root.ownerDocument,el=(tag,text)=>{const n=d.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
  root.className='depot-history';root.append(el('h3',name));
  const controls=el('div'),output=el('div'),buttons=[];
  controls.className='depot-range';controls.setAttribute('role','group');controls.setAttribute('aria-label','Zeitraum: '+name);
  for(const [key,label] of [['1h','1h'],['1d','1 Tag'],['1w','1 Woche']]){
    const b=el('button',label);b.type='button';b.dataset.range=key;
    b.addEventListener('click',()=>onRange(key));buttons.push(b);controls.append(b);
  }
  output.setAttribute('aria-live','polite');root.append(controls,output);
  function render(model,range='1d'){
    for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.range===range));
    output.replaceChildren();
    if(pionexOnly&&['ready','empty'].includes(model?.status)&&model.scope==='PIONEX'&&model.currency==='USD/USDT'&&model.truncated===true)
      output.append(el('p','Begrenzter Verlauf: Dieser Abruf ist auf höchstens 2.200 der neuesten gespeicherten Messpunkte begrenzt. Ältere Punkte sind nicht enthalten.'));
    if(!model||model.status!=='ready'||pionexOnly&&(model.scope!=='PIONEX'||model.currency!=='USD/USDT')){
      output.append(el('p',model?.status==='empty'?(pionexOnly?'Noch keine Pionex-Verlaufspunkte im gewählten Zeitraum.':'Für diesen Zeitraum sind noch keine vollständigen Bewertungen gespeichert.'):'Verlauf nicht verfügbar.'));return;
    }
    const vals=model.points.map(p=>p.totalUsd),low=Math.min(...vals),high=Math.max(...vals),span=high-low||Math.max(1,high*.01),base=high===low?low-span/2:low;
    const ns='http://www.w3.org/2000/svg',svg=d.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 320 174');svg.setAttribute('role','img');
    svg.setAttribute('aria-label',`Gespeicherter ${pionexOnly?'Pionex-Wert':'Depotwert'}, ${model.points.length} Messpunkte. Minimum ${money(low)}, Maximum ${money(high)}. Keine Renditeberechnung.`);
    const coord=p=>[12+(p.timestamp-model.start)/(model.end-model.start)*296,132-(p.totalUsd-base)/span*112];
    for(const segment of model.segments){
      const line=d.createElementNS(ns,'polyline');line.setAttribute('points',segment.map(p=>coord(p).join(',')).join(' '));line.setAttribute('fill','none');line.setAttribute('stroke','currentColor');line.setAttribute('stroke-width','2');svg.append(line);
      // Keep isolated readings visible without covering dense curves in markers.
      if(segment.length>24)continue;
      for(const p of segment){const c=d.createElementNS(ns,'circle'),[x,y]=coord(p);c.setAttribute('cx',x);c.setAttribute('cy',y);c.setAttribute('r','2');c.setAttribute('fill','currentColor');svg.append(c);}
    }
    const axis=d.createElementNS(ns,'line');
    for(const [key,value] of Object.entries({x1:12,x2:308,y1:142,y2:142,stroke:'currentColor','stroke-opacity':'.35'}))axis.setAttribute(key,value);
    svg.append(axis);
    for(const [time,x,anchor] of [[model.start,12,'start'],[(model.start+model.end)/2,160,'middle'],[model.end,308,'end']]){
      const tick=d.createElementNS(ns,'text');
      tick.setAttribute('x',x);tick.setAttribute('y',162);tick.setAttribute('text-anchor',anchor);tick.setAttribute('fill','currentColor');tick.setAttribute('font-size','10');
      tick.textContent=new Date(time).toLocaleString('de-AT',range==='1w'?{day:'2-digit',month:'2-digit'}:range==='1d'?{weekday:'short',hour:'2-digit',minute:'2-digit'}:{hour:'2-digit',minute:'2-digit'});svg.append(tick);
    }
    const notes=el('details');notes.className='metric-notes';notes.append(el('summary','Messdetails'));
    notes.append(el('p','Zeitachse: '+new Date(model.start).toLocaleString('de-AT')+' bis '+new Date(model.end).toLocaleString('de-AT')+' (lokale Zeit). Vorhandene Messungen: '+new Date(model.points[0].timestamp).toLocaleString('de-AT')+' bis '+new Date(model.points.at(-1).timestamp).toLocaleString('de-AT')+'.'));
    if(pionexOnly)notes.append(el('p','Nur bestätigtes Pionex-Eigenkapital. Zeitachse: Quellenzeit; Speicherung erfolgt später. Kein Gesamtvermögen.'));
    const stats=el('p');stats.className='depot-history-stats';
    stats.append(el('span',model.points.length+' Messpunkte'),el('span','Min. '+money(low)),el('span','Max. '+money(high)));
    output.append(svg,stats);
    if(model.segments.length>1){
      const warning=el('p','Verlauf unterbrochen · Die Kurve verbindet keine getrennten Messreihen.');
      warning.className='coverage-warning';output.append(warning);
    }
    output.append(notes);
    const first=model.points[0],last=model.points.at(-1);
    notes.append(el('p',`Erster Punkt: ${new Date(first.timestamp).toLocaleString('de-AT')} · ${money(first.totalUsd)}`),el('p',`Letzter gespeicherter Verlaufspunkt (lokale Zeit): ${new Date(last.timestamp).toLocaleString('de-AT')} · ${money(last.totalUsd)}`));
    notes.append(el('p','Der letzte Verlaufspunkt ist eine gespeicherte Messung und kann vom separat angezeigten Bewertungsstand abweichen.'));
    notes.append(el('p',model.gaps?'Datenlücken: unterbrochene oder ausgeschlossene Messungen werden nicht verbunden.':'Gespeicherte Bewertungen; vor dem ersten und nach dem letzten Punkt bleibt die Kurve offen.'));
    notes.append(el('p','Ein- und Auszahlungen können den Verlauf verändern. Keine P/L- oder Renditeberechnung; keine Cashflowbereinigung.'));
  }
  return {render};
}
