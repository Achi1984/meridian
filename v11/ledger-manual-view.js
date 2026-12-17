import {createLedgerManualClient} from './ledger-manual-client.js?v=B20-M11-FIX11';
import {parseLedgerManualText} from './ledger-manual-model.js?v=B20-M11-FIX11';
const messages={locked:'App entsperren, um Ledger-Bestände zu laden.',loading:'Ledger-Bewertung wird geladen.',
  ready:'Manuell erfasste Mengen; keine automatische Wallet-Abfrage.',saving:'Ledger-Mengen werden gespeichert.',
  saved:'Gespeichert. Ledger neu laden, um den gespeicherten Stand mit aktuellen Kursen anzuzeigen.',
  unavailable:'Ledger-Stand konnte nicht geladen oder geprüft werden. Bitte erneut laden; fehlende Daten bedeuten keinen Nullbestand. Pionex bleibt unabhängig.',conflict:'Depot wurde zwischenzeitlich geändert. Vor erneutem Speichern neu laden.',
  write_denied:'Schreibberechtigung nicht bestätigt. Neu laden und den separaten Schreibschlüssel prüfen.',
  write_unknown:'Speicherergebnis unbekannt. Nicht erneut senden; zuerst neu laden und gespeicherten Stand vergleichen.'};
export function mountLedgerManual(root,{access,onValuation,createClient=createLedgerManualClient}={}){
  const doc=root.ownerDocument,el=(tag,text)=>{const n=doc.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
  const section=el('section'),status=el('p'),content=el('div'),load=el('button','Ledger aktualisieren');
  section.className='card ledger-manual';status.setAttribute('role','status');load.type='button';
  const editor=el('details'),summary=el('summary','Mengen bearbeiten'),form=el('form');
  const quantities=el('textarea'),observed=el('input'),key=el('input'),save=el('button','Ledger-Mengen speichern');
  quantities.rows=8;quantities.name='ledger-holdings';quantities.setAttribute('aria-label','Ledger-Mengen: Symbol; Menge je Zeile');
  observed.type='datetime-local';observed.name='ledger-observed-at';observed.setAttribute('aria-label','Stand der manuell geprüften Ledger-Mengen');
  key.type='password';key.autocomplete='off';key.name='ledger-write-key';key.setAttribute('aria-label','Separater Meridian-Schreibschlüssel');
  save.type='submit';save.disabled=true;
  const field=(label,node)=>{const wrap=el('label',label);wrap.append(node);return wrap;};
  form.append(el('p','Ersetzt ausschließlich die Ledger-Mengen. Format je Zeile: SYMBOL;MENGE. Dezimalpunkt oder Dezimalkomma, keine Tausendertrennzeichen. Nullbestände sind erlaubt.'),
    field('Mengen',quantities),field('Bestandsstand (deine Ortszeit)',observed),
    field('Separater Schreibschlüssel (nicht das App-Passwort)',key),
    el('p','Der Schreibschlüssel wird nur für diesen Speichervorgang verwendet. Kurse werden nicht manuell gespeichert.'),save);
  editor.append(summary,form);section.append(el('h3','Ledger · manuelle Bestände'),
    el('p','Öffentliche USDT-Kurse · nur Ledger, kein Gesamtvermögen'),load,status,content,editor);root.append(section);
  const command=doc.getElementById?.('command-portfolio'),tile=el('div'),balance=el('strong');
  tile.className='command-ledger';tile.hidden=true;
  tile.append(el('span','Ledger'),balance);command?.append(tile);
  let ready=false,disposed=false;
  const client=createClient({shouldRenew:()=>!doc.hidden&&!editor.open&&access.isUnlocked()&&
    ['command','depot'].includes(doc.querySelector('#nav [aria-current="page"]')?.dataset.v),getToken:access.getToken,onLock:()=>access.lock(),onChange:s=>{
    if(disposed)return;onValuation?.(s.status==='ready'?s.model:null);ready=s.status==='ready';save.disabled=!ready;load.disabled=['loading','saving','locked'].includes(s.status);
    status.textContent=messages[s.status]||messages.unavailable;content.replaceChildren();
    if(s.status==='locked'){quantities.value='';observed.value='';key.value='';editor.open=false;}
    if(s.status==='saving')key.value='';
    tile.hidden=s.status==='locked';balance.textContent=s.status==='loading'?'Lädt …':'Bewertung offen';
    if(!ready)return;
    if(!s.model){
      status.textContent='Noch kein manueller Ledger-Mengenstand gespeichert. Das bestätigt weder ein leeres Wallet noch einen Wert von null.';
      content.append(el('p','Unter „Mengen bearbeiten“ kannst du deine geprüften Mengen und deren Bestandszeit erfassen. Es erfolgt keine automatische Wallet-Abfrage.'));
      return;
    }
    const m=s.model;
    balance.textContent=m.total===null?'Kurse unvollständig':new Intl.NumberFormat('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2}).format(m.total)+' USDT';
    content.append(el('p','Mengenstand: '+new Date(m.observedAt).toLocaleString('de-AT')));
    const ageDays=Math.floor((Date.now()-new Date(m.observedAt).getTime())/864e5);
    if(ageDays>14){  // manual quantities age silently; ask for a check after two weeks
      const stale=el('p','Mengenstand ist '+ageDays+' Tage alt · bitte unter „Mengen bearbeiten“ prüfen.');
      stale.className='ledger-stale';content.append(stale);
    }
    const qty=q=>Number.isFinite(Number(q))?new Intl.NumberFormat('de-AT',{maximumFractionDigits:8}).format(Number(q)):String(q);
    const list=el('ul');for(const row of m.holdings){
      if(Number(row.quantity)===0) continue;  // zero holdings add nothing to the list
      list.append(el('li',row.symbol+': '+qty(row.quantity)+' · '+(row.value===null?'Bewertung nicht verfügbar':new Intl.NumberFormat('de-AT',{maximumFractionDigits:2,minimumFractionDigits:2}).format(row.value)+' USDT')));
    }content.append(list,el('p',m.total===null?'Ledger-Gesamtbewertung unvollständig; fehlende Kurse sind nicht null.':'Ledger-Bewertung: '+new Intl.NumberFormat('de-AT',{maximumFractionDigits:2,minimumFractionDigits:2}).format(m.total)+' USDT'));
    content.append(el('p',m.pricesAt?'Kursquelle: Binance Spot · abgerufen '+new Date(m.pricesAt).toLocaleString('de-AT')+'. Die Quelle liefert keinen eigenen Kurszeitpunkt; nach 3 Minuten wird die Bewertung ausgeblendet.':Number.isFinite(m.total)?'Für diese Bestände ist kein Coin-Kurs erforderlich.':'Keine frischen vollständigen Bewertungskurse.'));
  }});
  const loadHandler=()=>client.load(),saveHandler=event=>{
    event.preventDefault();if(!ready)return;
    const date=new Date(observed.value),at=Number.isFinite(date.getTime())?date.toISOString():'';
    const snapshot=parseLedgerManualText(quantities.value,at);
    if(!snapshot){status.textContent='Mengen und Bestandszeit prüfen: eindeutige Symbole, nichtnegative Mengen und kein zukünftiger Zeitpunkt.';return;}
    if(!key.value.trim()){status.textContent='Separaten Schreibschlüssel eingeben.';return;}
    const writeKey=key.value;key.value='';client.save(snapshot,writeKey);
  };
  load.addEventListener('click',loadHandler);form.addEventListener('submit',saveHandler);
  const unregister=access.registerReader(()=>client.lock(),()=>client.revalidate());
  const unsubscribe=access.subscribe(s=>{if(s.status==='unlocked'){load.disabled=false;status.textContent='Ledger laden, bevor Mengen gespeichert werden.';}else client.lock();});
  load.disabled=!access.isUnlocked();status.textContent=load.disabled?messages.locked:'Ledger laden, bevor Mengen gespeichert werden.';
  return {loadFromDashboard:payload=>client.load(payload),dispose(){tile.remove();client.dispose();disposed=true;unregister();unsubscribe();load.removeEventListener('click',loadHandler);form.removeEventListener('submit',saveHandler);section.remove();}};
}

