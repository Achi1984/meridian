import {pionexReadNotice} from './pionex-read-notice.js';
import {liquidationNotice,mountPionexLiquidationWarning} from './pionex-liquidation-warning.js?v=B20-M11-FIX11';
import {mountCommandChart} from './command-chart.js?v=B20-M11-FIX11';
import {appAccess,refreshOnOpen} from './app-access.js?v=B20-M11-FIX11';
import {createDepotReadClient} from './depot-read-client.js?v=B20-M11-FIX11';
import {createDepotReadView} from './depot-read-view.js?v=B20-M11-FIX11';
import {mountLedgerReview} from './ledger-review-view.js?v=B20-M11-FIX11';
import {mountLedgerManual} from './ledger-manual-view.js?v=B20-M11-FIX11';

export function displayedPositionSize(row){
  const leg=row.side==='LONG'?row.sizeLong:row.sizeShort;
  if(row.positionSide==='BOTH')return Number.isFinite(row.netSize)?Math.abs(row.netSize):null;
  if(Number.isFinite(leg)&&leg!==0)return Math.abs(leg);
  return Number.isFinite(row.netSize)?Math.abs(row.netSize):leg;
}

export function commandTotalUsd(pionex,ledger,okx,quote,now){
  if(![pionex,ledger,okx].every(x=>Number.isFinite(x?.value)&&x.value>=0&&x.until>=now)||
     !['USD','USDT'].includes(pionex.currency)||ledger.currency!=='USDT'||
     !Number.isFinite(quote?.price)||quote.price<=0||!(quote.until>now))return null;
  const total=(pionex.currency==='USD'?pionex.value:pionex.value*quote.price)+ledger.value*quote.price+okx.value;
  return Number.isFinite(total)?total:null;
}

const hex=bytes=>Array.from(bytes,n=>n.toString(16).padStart(2,'0')).join('');
async function viewTag(salt,row){
  const input=new TextEncoder().encode(JSON.stringify([salt,'futures_lite',row.id,row.coin,row.inverse]));
  return hex(new Uint8Array(await crypto.subtle.digest('SHA-256',input)).subarray(0,12));
}

export async function buildMultiView(entries,now=Date.now()){
  if(!entries.length||entries.length>100)throw Error('invalid_selection');
  const salt=hex(crypto.getRandomValues(new Uint8Array(16)));
  const notes=await Promise.all(entries.map(async entry=>{
    if(!entry.id||!entry.coin||!['LONG','SHORT'].includes(entry.side)||!(entry.leverage>0&&entry.leverage<=10000))throw Error('invalid_terms');
    return (await viewTag(salt,entry))+'~'+(entry.side==='LONG'?'L':'S')+entry.leverage;
  }));
  return '#multi=v1.'+salt+'.'+now.toString(36)+'.'+notes.join(',');
}

export async function applyMultiView(fragment,rows){
  const notes=new Map();
  if(typeof fragment!=='string'||fragment.length>6000)return notes;
  const match=/^#multi=v1\.([a-f0-9]{32})\.([0-9a-z]{1,10})\.(.+)$/.exec(fragment);
  if(!match)return notes;
  const date=Number.parseInt(match[2],36);
  if(date<=0||date>Date.now()+60000)return notes;
  const confirmedAt=new Date(date).toISOString();
  const terms=new Map();
  for(const item of match[3].split(',')){
    const fields=/^([a-f0-9]{24})~([LS])(\d+(?:\.\d+)?)$/.exec(item);
    if(!fields||terms.has(fields[1])||terms.size>=100)return notes;
    const leverage=Number(fields[3]);if(!(leverage>0&&leverage<=10000))return notes;
    terms.set(fields[1],{side:fields[2]==='L'?'LONG':'SHORT',leverage,confirmedAt});
  }
  await Promise.all(rows.map(async row=>{
    const note=terms.get(await viewTag(match[1],row));
    if(note&&!row.manualTerms&&(!row.side||row.side===note.side)&&(!row.leverage||row.leverage===note.leverage))notes.set(row.id,note);
  }));
  return notes;
}

export function walletMultiPositions(account){
  const wallet=account?.wallet;
  const positions=[],ids=new Set();
  let complete=account?.walletStatus==='OK' && Array.isArray(wallet?.botEntries) &&
    wallet.botPaginationComplete===true && wallet.botScopeCategoriesVerified===true;
  for(const row of Array.isArray(wallet?.botEntries)?wallet.botEntries:[]){
    const type=String(row?.buOrderType??'').toLowerCase();
    if(type!=='futures_lite'){
      if(row?.walletCategory==='FUTURES_LITE')complete=false;
      continue;
    }
    if(!row.buOrderId){complete=false;continue;}
    if(ids.has(row.buOrderId))continue;
    ids.add(row.buOrderId);
    const coin=String(row.investmentToken??'').trim().toUpperCase();
    const inverse=String(row.cateType??'').toLowerCase()==='inverse';
    const base=Array.isArray(row.baseList)?row.baseList.join(' / '):'';
    const asset=inverse && coin ? coin : base;
    positions.push({asset:asset||'Futures',inverse,coin,investment:row.investmentAmount,
      profit:row.profit,profitCoin:row.profitToken||(inverse?coin:null),
      estimatedSide:row.estimatedSide,sampleCount:row.directionSamples?.length??0,id:row.buOrderId,manualTerms:row.manualTerms,side:row.positionSide||row.manualTerms?.side,leverage:row.leverage??row.manualTerms?.leverage});
  }
  return {positions,complete};
}

export function groupMultiPositions(rows,prices){
  const groups=new Map();
  function inUsd(amount,token){
    if(!Number.isFinite(amount)||!token)return null;
    if(amount===0)return 0;
    const rate=token==='USD'?1:prices?.[token]?.priceInUsd;
    const value=amount*rate;
    return Number.isFinite(rate)&&rate>0&&Number.isFinite(value)?value:null;
  }
  for(const row of rows){
    const asset=row.asset.trim().toUpperCase();
    if(!groups.has(asset))groups.set(asset,{asset,rows:[],investmentUsd:0,profitUsd:0});
    const group=groups.get(asset);
    const investmentUsd=inUsd(row.investment,row.coin);
    const profitUsd=inUsd(row.profit,row.profitCoin?.toUpperCase());
    group.rows.push({...row,investmentUsd,profitUsd});
    for(const [key,value] of Object.entries({investmentUsd,profitUsd})){
      const sum=group[key]+value;
      group[key]=group[key]!==null&&value!==null&&Number.isFinite(sum)?sum:null;
    }
  }
  return [...groups.values()].sort((a,b)=>a.asset.localeCompare(b.asset));
}

// These are two distinct Pionex products. A complete empty list is a confirmed zero.
export function commandPositions(account,syncStatus){
  const at=Date.parse(account?.updatedAt??account?.snapshotAt);
  if(syncStatus!=='OK'||!Number.isFinite(at))return null;
  const multi=walletMultiPositions(account);
  const sizes=Array.isArray(account.futuresPositions) && account.futuresPositionsComplete===true
    ?account.futuresPositions.map(row=>row && displayedPositionSize(row)):null;
  return {at,until:at+15*60*1000,multi:multi.complete?multi.positions.length:null,
    cross:sizes && sizes.every(Number.isFinite)?sizes.filter(n=>n!==0).length:null};
}

function mountAccountPanels(doc,root,access,now,refresh){
  const el=(tag,text)=>{const node=doc.createElement(tag);if(text!==undefined)node.textContent=text;return node;};
  const command=doc.getElementById('view-command'),card=el('section'),value=el('strong','—'),note=el('p');
  card.className='card account-total';value.className='portfolio-value';
  card.append(el('h1','Gesamtvermögen'),value,note);
  command.prepend(card);command.classList.add('accounts-only');
  const chart=mountCommandChart(card,value,note,access,now);
  const liquidationWarning=mountPionexLiquidationWarning(doc,doc.getElementById('view-bots')||command,now);
  const sourceDetails=command.querySelector('.command-source-details');
  const context=command.querySelector('.command-context-details');
  const botOverview=command.querySelector('[aria-labelledby="command-bots-heading"]');
  if(botOverview)root.after(botOverview);
  const system=el('details');system.className='command-system';
  system.append(el('summary','Systemdetails'));
  for(const section of [context,sourceDetails])if(section)system.append(section);
  card.append(system);
  const overview=el('div'),positionState=el('div'),riskState=el('button');
  overview.className='command-checks';riskState.type='button';
  riskState.onclick=()=>doc.querySelector('#nav button[data-v="bots"]')?.click();
  overview.append(positionState,riskState);
  note.after(overview);
  const syncNote=el('p');syncNote.hidden=true;overview.after(syncNote);
  let positionCount=null,monitor=null,checksExpiry=null,accountSync=null;
  function showChecks(){
    clearTimeout(checksExpiry);
    if(!access.isUnlocked()){
      syncNote.hidden=true;syncNote.textContent="";positionState.replaceChildren();riskState.replaceChildren();overview.hidden=true;return;
    }
    const t=now(),current=positionCount && positionCount.at<=t && positionCount.until>t;
    const counts=current?positionCount:null;
    const label=n=>Number.isSafeInteger(n)?String(n):'unbekannt';
    overview.hidden=false;
    positionState.replaceChildren(el('strong','Pionex · gemeldete Positionen'),
      el('span','Multi '+label(counts?.multi)+' · Cross/Isolated '+label(counts?.cross)));
    const risk=liquidationNotice(monitor,t);
    riskState.dataset.tone=risk.alerts.length?'danger':risk.title==='Liquidationsüberwachung unvollständig'?'warn':'quiet';
    riskState.replaceChildren(el('strong',risk.title),el('span','In Bots prüfen →'));
    const notice=pionexReadNotice(accountSync,t);
    syncNote.textContent=notice.text;syncNote.hidden=!notice.text;
    const next=Math.min(current?positionCount.until:Infinity,risk.expiresAt??Infinity,notice.until);
    if(Number.isFinite(next))checksExpiry=setTimeout(showChecks,Math.max(1,next-t));
  }
  const panel=el('section'),positions=el('div'),list=el('div'),form=el('form');
  panel.className='card account-trades';panel.append(el('h3','Pionex · Meine Trades'),positions,el('h4','Letzte Ausführungen'),form,list);
  const market=el('select'),symbol=el('input'),submit=el('button','Ausführungen laden');
  for(const [key,title] of [['spot','Spot'],['futures','Futures']]){
    const option=el('option',title);option.value=key;market.append(option);
  }
  market.setAttribute('aria-label','Pionex-Markt');symbol.setAttribute('aria-label','Handelspaar');
  symbol.value='BTC_USDT';symbol.required=true;submit.type='submit';form.append(market,symbol,submit);
  root.append(panel);
  let editor=null,saveRequest=null,snapshotGeneration=0;
  const saveStatus=el('p');
  saveStatus.setAttribute('role','status');panel.append(saveStatus);
  function closeEditor(){
    saveRequest?.abort();saveRequest=null;
    editor?.remove();editor=null;
  }
  function editTerms(rows,snapshotAt){
    closeEditor();saveStatus.textContent='';
    const box=el('form'),fields=[];
    editor=box;box.append(el('h4','Multi-Positionen bestätigen'));
    for(const row of rows){
      const line=el('fieldset'),side=el('select'),lever=el('input');
      line.append(el('legend',row.asset+' · '+row.investment+' '+row.coin));
      for(const [value,label] of [['','Überspringen'],['LONG','Long'],['SHORT','Short']]){
        const option=el('option',label);option.value=value;side.append(option);
      }
      side.setAttribute('aria-label','Richtung '+row.asset);
      lever.type='number';lever.step='any';lever.placeholder='Hebel';lever.setAttribute('aria-label','Hebel '+row.asset);
      line.append(side,lever);
      const ref=el('input'),observed=el('input');
      if(row.inverse){
        ref.type='number';ref.step='any';ref.min='0';ref.placeholder='Preis in USDT';
        observed.type='datetime-local';
        const label=el('label','Optionaler Liq.-Referenzpreis '),stamp=el('label','Ablesezeit (Gerätezeit) ');
        label.append(ref);stamp.append(observed);line.append(label,stamp);
        line.append(el('small','Ab dem nächsten Abruf im gemeinsamen Depot. Vergleich mit USDT-M statt COIN-M, 60 Min. ab Ablesung. Unter 10 % bei aktivem Push. Bei Marginänderung neu bestätigen. Leer speichern entfernt die Referenz.'));
      }
      box.append(line);fields.push({row,side,lever,ref,observed});
    }
    const keyLabel=el('label','Meridian-Schreibschlüssel '),key=el('input');
    key.type='password';key.autocomplete='off';key.required=true;keyLabel.append(key);
    const save=el('button','Bestätigungen speichern'),cancel=el('button','Abbrechen');
    save.type='submit';cancel.type='button';cancel.onclick=()=>closeEditor();
    const personal=el('button','Persönlichen Depotlink erstellen');personal.type='button';
    personal.onclick=async()=>{
      if(!access.isUnlocked())return;
      const chosen=fields.filter(f=>f.side.value).map(({row,side,lever})=>({...row,side:side.value,leverage:lever.valueAsNumber}));
      try{
        const fragment=await buildMultiView(chosen);
        if(editor!==box||!access.isUnlocked())return;
        const url=new URL(doc.location.href);url.hash=fragment;
        const link=el('a','Persönliche Depotansicht öffnen');link.href=url.href;
        doc.defaultView.history.replaceState(null,'',url.href);
        closeEditor();saveStatus.replaceChildren(link);refresh();
      }catch{if(editor===box)saveStatus.textContent='Richtung und positiven Hebel für mindestens eine Position prüfen.';}
    };
    const shared=el('details');shared.append(el('summary','Im gemeinsamen Depot speichern'),keyLabel,save);
    box.append(personal,cancel,shared);panel.insertBefore(box,form);box.scrollIntoView?.({block:'center'});
    box.onsubmit=async event=>{
      event.preventDefault();
      if(saveRequest||!access.isUnlocked())return;
      if(fields.some(f=>f.ref.value && (!f.observed.value||!f.side.value||!(f.ref.valueAsNumber>0)))){
        saveStatus.textContent='Richtung, positiven Referenzpreis und Ablesezeit prüfen.';return;
      }
      const entries=fields.filter(f=>f.side.value).map(({row,side,lever,ref,observed})=>({
        ...(ref.value?{reference:{price:ref.valueAsNumber,investment:row.investment,observedAt:new Date(observed.value).getTime()}}:{}),
        id:row.id,coin:row.coin,side:side.value,leverage:lever.valueAsNumber,previous:row.manualTerms?.confirmedAt??null
      }));
      if(entries.some(e=>e.reference && !(e.reference.observedAt<=now() && now()-e.reference.observedAt<3600000))){
        saveStatus.textContent='Ablesung muss innerhalb der letzten 60 Minuten liegen.';return;
      }
      if(!entries.length||entries.some(e=>!Number.isFinite(e.leverage)||e.leverage<=0)){
        saveStatus.textContent='Für jede gewählte Position einen positiven Hebel eintragen.';return;
      }
      const ctl=new AbortController();saveRequest=ctl;save.disabled=true;
      const timer=setTimeout(()=>ctl.abort(),10000);
      try{
        const response=await fetch('https://p01--achi-meridian--ttvk44grdlp7.code.run/api/private/pionex-multi-confirmations',{
          method:'POST',credentials:'omit',redirect:'error',cache:'no-store',referrerPolicy:'no-referrer',signal:ctl.signal,
          headers:{'content-type':'application/json',authorization:'Bearer '+access.getToken(),'x-meridian-write-token':key.value.trim()},
          body:JSON.stringify({snapshotAt,entries})
        });
        if(editor!==box)return;
        if(response.status===409){closeEditor();saveStatus.textContent='Daten geändert. Bitte die aktualisierten Positionen prüfen.';refresh();return;}
        if(response.status===401||response.status===403){saveStatus.textContent='Schreibzugang prüfen.';return;}
        if(!response.ok)throw Error();
        const receipt=await response.json();
        if(editor!==box)return;
        if(receipt.ok!==true||receipt.count!==entries.length)throw Error();
        closeEditor();saveStatus.textContent=entries.length+' Positionen bestätigt.';refresh();
      }catch{if(editor===box)saveStatus.textContent='Speicherung unbestätigt. Bitte Depot aktualisieren.';}
      finally{clearTimeout(timer);key.value='';if(saveRequest===ctl)saveRequest=null;save.disabled=false;}
    };
  }
  let multiSort="coin";
  let active=null,pionex=null,ledger=null,okx=null,expiry=null;
  let quote=null,request=null,retryAt=0,closed=false;
  function clearQuote(){
    request?.abort();request=null;quote=null;retryAt=0;
  }
  async function refreshQuote(){
    const ctl=new AbortController();
    request=ctl;
    const timeout=setTimeout(()=>ctl.abort(),8000);
    try{
      const response=await fetch('https://api.exchange.coinbase.com/products/USDT-USD/ticker',{
        credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal:ctl.signal
      });
      if(!response.ok)throw Error('quote');
      const data=await response.json(),at=Date.parse(data.time),price=Number(data.price);
      if(request!==ctl)return;
      if(typeof data.price!=='string'||!Number.isFinite(price)||price<=0||!Number.isFinite(at)||at>now()||at+180000<=now())throw Error('quote');
      quote={price,until:at+180000};
    }catch{if(request===ctl)quote=null;}
    finally{
      clearTimeout(timeout);
      if(request===ctl){request=null;retryAt=now()+15000;render();}
    }
  }
  const fmt=new Intl.NumberFormat('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2});
  function render(){
    clearTimeout(expiry);
    if(closed)return;
    const t=now(),missing=[];
    for(const [label,item] of [['Pionex',pionex],['Ledger',ledger],['OKX',okx]]){
      if(!item||item.until<t)missing.push(label);
    }
    if(!missing.length && !['USD','USDT'].includes(pionex.currency))missing.push('Pionex-Währung');
    if(!missing.length && ledger.currency!=='USDT')missing.push('Ledger-Währung');
    if(!missing.length && (!quote||quote.until<=t)){
      missing.push('USDT/USD-Kurs');
      if(!request && access.isUnlocked() && !doc.hidden){
        if(t>=retryAt)void refreshQuote();
        else expiry=setTimeout(render,retryAt-t+1);
      }
    }
    const total=missing.length?null:commandTotalUsd(pionex,ledger,okx,quote,t);
    chart.update(total,missing);
    if(!missing.length)expiry=setTimeout(render,Math.max(1,Math.min(pionex.until,ledger.until,okx.until,quote.until)-t+1));
  }
  function amount(x){return (typeof x==='number'||typeof x==='string'&&/^\d+(\.\d+)?$/.test(x))&&Number.isFinite(+x)&&+x>=0;}
  function snapshot(payload,personalNotes=null){
    const generation=++snapshotGeneration;
    const data=payload?.private===true?payload.data:null;
    accountSync=data?.pionexAccountSync??null;
    monitor=data?.pionexLiquidationMonitor??null;
    positionCount=commandPositions(data?.pionexAccount,data?.pionexAccountSync?.status);
    showChecks();
    liquidationWarning.update(monitor,data);
    const matches=(Array.isArray(data?.portfolio?.manualVenueBalances)?data.portfolio.manualVenueBalances:[])
      .filter(r=>String(r?.venue??r?.name).trim().toUpperCase()==='OKX'&&
        ['OKX_READ_API_ASSET_VALUATION','USER_CONFIRMED_PORTFOLIO_AUTHORITY'].includes(r.source));
    okx=null;
    if(matches.length===1){
      const r=matches[0],n=r.valueUsd??r.totalUsd??r.equityUsd??(r.currency==='USD'?r.value:null),raw=r.updatedAt??r.snapshotAt??r.asOf;
      const at=typeof raw==='number'?raw:Date.parse(raw);
      if(amount(n)&&Number.isFinite(at)&&at<=now())okx={value:+n,until:at+86400000};
    }
    const a=data?.pionexAccount,rows=a?.futuresPositions;
    const expanded=new Set(Array.from(positions.querySelectorAll('details[data-asset][open]'),d=>d.dataset.asset));
    positions.replaceChildren(el('h4','Offene Futures-Positionen'));
    if(!a||data?.pionexAccountSync?.status!=='OK')positions.append(el('p','Positionsdaten fehlen.'));
    else{
      const when=Date.parse(a.updatedAt??a.snapshotAt);
      positions.append(el('small',Number.isFinite(when)?'Stand '+new Date(when).toLocaleString('de-AT',{timeZone:'Europe/Vienna'})+' Wien':'Stand unbekannt'));
      const open=(Array.isArray(rows)?rows:[]).filter(r=>[r.netSize,r.sizeLong,r.sizeShort].some(x=>Number.isFinite(x)&&x!==0));
      const multi=walletMultiPositions(a);
      const fragment=doc.location?.hash??'';
      if(!personalNotes&&fragment.startsWith('#multi=')){
        void applyMultiView(fragment,multi.positions).then(notes=>{
          if(!closed&&generation===snapshotGeneration&&access.isUnlocked()&&doc.location.hash===fragment)snapshot(payload,notes);
        }).catch(()=>{});
      }
      for(const row of multi.positions){
        const note=personalNotes?.get(row.id);
        if(note){row.side=note.side;row.leverage=note.leverage;row.viewNote=note;}
        if(!row.side&&['LONG','SHORT'].includes(row.estimatedSide)){
          row.side=row.estimatedSide;row.estimated=true;
        }
      }
      if(multi.positions.length){
        const edit=el('button','Richtung und Hebel bestätigen · Referenzpreis');edit.type='button';
        edit.onclick=()=>editTerms(multi.positions,a.updatedAt);positions.append(edit);
      }
      const quantity=new Intl.NumberFormat('de-AT',{maximumSignificantDigits:8});
      positions.append(el('h4',multi.positions.length||multi.complete?'Multi · '+multi.positions.length+' gemeldet':'Multi · Daten fehlen'));
      function usd(value,signed=false){
        if(!Number.isFinite(value))return '—';
        if(value!==0&&Math.abs(value)<0.005)return (value<0?'−':signed?'+':'')+'< 0,01 USD';
        return (signed&&value>0?'+':'')+fmt.format(value)+' USD';
      }
      function native(value,token){
        return Number.isFinite(value)&&token?quantity.format(value)+' '+token:'—';
      }
      const groups=groupMultiPositions(multi.positions,a.wallet?.prices);
      const legs=groups.flatMap(group=>group.rows);
      const valued=legs.filter(row=>Number.isFinite(row.investmentUsd)&&Number.isFinite(row.profitUsd)).length;
      if(legs.length){
        const total=key=>multi.complete&&legs.every(row=>Number.isFinite(row[key]))
          ?legs.reduce((sum,row)=>sum+row[key],0):null;
        const investment=total('investmentUsd'), profit=total('profitUsd');
        const header=el('div');header.className='multi-total';
        const pnl=el('strong','Gesamt-PnL '+usd(profit,true));
        pnl.className=profit>0?'paper-gain':profit<0?'paper-loss':'';
        header.append(el('span','Investiert '+usd(investment)),pnl);
        if(valued!==legs.length||!multi.complete)header.append(el('small',valued+' von '+legs.length+' gemeldeten Positionen vollständig bewertet'));
        positions.append(header);
      }
      const cards=el('div'), entries=new Map();
      function sortCards(){
        const sorted=[...groups];
        if(multiSort!=='coin')sorted.sort((a,b)=>{
          if(a.profitUsd===null)return b.profitUsd===null?0:1;
          if(b.profitUsd===null)return -1;
          return multiSort==='gains'?b.profitUsd-a.profitUsd:a.profitUsd-b.profitUsd;
        });
        for(const group of sorted)cards.append(entries.get(group));
      }
      if(groups.length>1){
        const label=el('label','Sortierung '),select=el('select');
        for(const [key,name] of [['coin','Coin A–Z'],['gains','Gewinner zuerst'],['losses','Verlierer zuerst']]){
          const option=el('option',name);option.value=key;select.append(option);
        }
        select.value=multiSort;
        select.onchange=()=>{multiSort=select.value;sortCards();};
        label.append(select);positions.append(label);
      }
      function sideBadge(side,count){
        const label=side==='LONG'||side==='LONG_EST'?'Long':side==='SHORT'||side==='SHORT_EST'?'Short':'Richtung offen';
        const badge=el('span',label+(side?.endsWith('_EST')?' (geschätzt)':'')+(count?' · '+count:''));
        badge.className='bot-card-badge position-direction';
        badge.setAttribute('data-side',label.toLowerCase());
        return badge;
      }
      for(const group of groups){
        const d=el('details'), summary=el('summary');
        d.className='multi-coin'; d.dataset.asset=group.asset; d.open=expanded.has(group.asset);
        const n=group.rows.length;
        const pnl=el('strong','PnL '+usd(group.profitUsd,true));
        pnl.className=group.profitUsd>0?'paper-gain':group.profitUsd<0?'paper-loss':'';
        summary.append(el('b',group.asset),pnl,el('small',n+(n===1?' Position':' Positionen')+' · Investiert '+usd(group.investmentUsd)));
        const directions=el('span');
        directions.className='multi-directions';
        const counts=new Map();
        for(const row of group.rows){
          const side=row.side==='LONG'||row.side==='SHORT'?row.side:null;
          const key=row.estimated?side+'_EST':side;
          counts.set(key,(counts.get(key)||0)+1);
        }
        for(const [side,count] of counts)directions.append(sideBadge(side,n>1?count:0));
        summary.append(directions);
        d.append(summary);
        for(const [index,row] of group.rows.entries()){
          const item=el('div');item.className='multi-leg';
          const title=['Position '+(index+1),row.inverse?'COIN-M':null,row.leverage?row.leverage+'×':null].filter(Boolean);
          const heading=el('b',title.join(' · '));
          heading.append(sideBadge(row.estimated?row.side+'_EST':row.side));
          item.append(heading,
            el('span','Investiert '+usd(row.investmentUsd)+' · '+native(row.investment,row.coin)),
            el('span','PnL '+usd(row.profitUsd,true)+' · '+native(row.profit,row.profitCoin)));
          if(row.estimated)item.append(el('small','Aus Kurs und Coin-PnL geschätzt · '+row.sampleCount+' Messpunkte'));
          if(!row.side&&row.inverse)item.append(el('small','Richtungserkennung · '+row.sampleCount+' Messpunkte · Muster noch uneindeutig'));
          if(row.viewNote)item.append(el('small','Persönliche Bestätigung · '+new Date(row.viewNote.confirmedAt).toLocaleString('de-AT',{timeZone:'Europe/Vienna'})+' Wien'));
          if(row.manualTerms)item.append(el('small','Manuell bestätigt · '+new Date(row.manualTerms.confirmedAt).toLocaleString('de-AT',{timeZone:'Europe/Vienna'})+' Wien'));
          d.append(item);
        }
        if(group.investmentUsd===null||group.profitUsd===null)d.append(el('small','USD-Bewertung unvollständig: Betrag, Währung oder Walletkurs fehlt.'));
        entries.set(group,d);
      }
      sortCards();positions.append(cards);
      if(!multi.complete)positions.append(el('p','Multi-Positionen möglicherweise unvollständig.'));
      positions.append(el('h4','Cross & Isolated'));
      if(!open.length)positions.append(el('p',Array.isArray(rows)?'Für Cross & Isolated wurde keine offene Position gemeldet.':'Positionsdaten fehlen.'));
      for(const r of open){
        const d=el('details'),summary=el('summary',r.symbol+' · '+r.side+' · PnL '+(Number.isFinite(r.unrealizedPnl)?fmt.format(r.unrealizedPnl):'—'));
        if(Number.isFinite(r.unrealizedPnl))summary.className=r.unrealizedPnl>0?'paper-gain':r.unrealizedPnl<0?'paper-loss':'';
        d.append(summary,el('p','Einstieg '+(r.avgPrice??'—')+' · Markpreis '+(r.markPrice??'—')+' · Hebel '+(r.leverage??'—')+' · Größe '+(displayedPositionSize(r)??'—')));
        positions.append(d);
      }
    }
    render();
  }
  function resetFills(){active?.abort();active=null;list.replaceChildren();}
  market.onchange=()=>{resetFills();symbol.value=market.value==='spot'?'BTC_USDT':'BTC_USDT_PERP';};
  symbol.oninput=resetFills;
  form.onsubmit=async e=>{
    e.preventDefault();resetFills();const token=access.getToken();if(!token)return;
    const pair=symbol.value.trim().toUpperCase(),venue=market.value;
    if(!/^[A-Z0-9]{1,20}_[A-Z0-9]{1,12}(?:_PERP)?$/.test(pair)){list.textContent='Handelspaar prüfen.';return;}
    const ctl=new AbortController();active=ctl;const timer=setTimeout(()=>ctl.abort(),12000);
    list.textContent='Ausführungen werden geladen …';
    try{
      const url='https://p01--achi-meridian--ttvk44grdlp7.code.run/api/private/pionex-fills?'+new URLSearchParams({market:venue,symbol:pair});
      const resp=await fetch(url,{headers:{authorization:'Bearer '+token},credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal:ctl.signal});
      if(active!==ctl||access.getToken()!==token)return;
      if(resp.status===401||resp.status===403){access.lock();return;}
      if(!resp.ok)throw Error();
      const data=await resp.json();
      if(active!==ctl||access.getToken()!==token)return;
      if(data.private!==true||data.symbol!==pair||data.market!==venue||!Array.isArray(data.fills))throw Error();
      list.replaceChildren(el('p',data.fills.length?'Jüngste Ausführungen · Herkunft manuell/Bot nicht bestätigt.':'Keine Ausführungen für dieses Handelspaar gemeldet.'));
      for(const f of data.fills){
        const d=el('details');
        d.append(el('summary',(f.side==='BUY'?'Kauf':'Verkauf')+' · '+pair+' · '+f.price),
          el('p',new Date(f.timestamp).toLocaleString('de-AT',{timeZone:'Europe/Vienna'})+' Wien · Menge '+f.size+' · Gebühr '+f.fee+' '+f.feeCoin));
        list.append(d);
      }
    }catch{if(active===ctl)list.textContent='Ausführungen nicht verfügbar. Handelspaar und Lesezugang prüfen.';}
    finally{clearTimeout(timer);if(active===ctl)active=null;}
  };
  showChecks();render();
  return {snapshot,valuation(m){ledger=Number.isFinite(m?.total)?{value:m.total,currency:m.valuationCurrency,until:m.priceExpiresAt??Infinity}:null;render();},
    update(state){pionex=state.status==='fresh'&&state.model?.source==='SERVER_PIONEX_CURRENT'?
      {value:state.model.totalUsd,currency:state.model.valuationCurrency,until:state.model.expiresAt}:null;
      if(state.status==='locked'){closeEditor();saveStatus.textContent='';clearQuote();resetFills();snapshot(null);ledger=null;okx=null;}
      render();},
    dispose(){closed=true;clearTimeout(checksExpiry);closeEditor();liquidationWarning.dispose();chart.dispose();clearQuote();resetFills();clearTimeout(expiry);card.remove();panel.remove();for(const section of [botOverview,context,sourceDetails])if(section)command.append(section);command.classList.remove('accounts-only');}};
}

// Use the authenticated reader for visible Pionex snapshots.
export function mountDepotReadAccess(document,window,{
  access=appAccess,createClient=createDepotReadClient,createView=createDepotReadView,createLedgerView=mountLedgerReview,
  pionexOnly=false,ledgerManual=false,createLedgerManualView=mountLedgerManual,now=Date.now,schedule=setTimeout,cancelSchedule=clearTimeout
}={}){
  const root=document.getElementById('depot-read-root');
  if(!root)return null;
  let client,view,ledgerReview,panels,unregister=()=>{},unsubscribe=()=>{},disposed=false,expiryTimer=null,expiryGeneration=0;
  let stopAutoRefresh=()=>{},reading=false;
  function cancelExpiry(){
    expiryGeneration++;
    if(expiryTimer!==null){cancelSchedule(expiryTimer);expiryTimer=null;}
  }
  try{
    view=createView(root,{pionexOnly,commandRoot:document.getElementById('command-portfolio'),getToken:access.getToken,
      createClient:options=>{
        const reader=createClient({...options,pionexOnly,onLedgerSnapshot:payload=>{panels?.snapshot(payload);ledgerReview?.loadFromDashboard?.(payload);},getToken:access.getToken,onChange:state=>{
          cancelExpiry();
          if(disposed)return;
          if(state.status==='locked'&&access.isUnlocked()){access.lock();return;}
          reading=state.status==='loading';
          options.onChange?.(state);panels?.update(state);
          if(state.status==='fresh'&&Number.isFinite(state.model?.expiresAt)){
            const generation=expiryGeneration;
            const delay=Math.max(0,state.model.expiresAt-now()+1);
            expiryTimer=schedule(()=>{
              if(disposed||generation!==expiryGeneration)return;
              expiryTimer=null;
              reader.revalidate();
              const tab=document.getElementById('nav')?.querySelector?.('[aria-current="page"]')?.dataset.v;
              if(ledgerManual&&!document.hidden&&access.isUnlocked()&&['command','depot'].includes(tab)&&!reading)void reader.refresh();
            },delay);
          }
        }});
        client=reader;
        unregister=access.registerReader(()=>reader.lock(),()=>view?.revalidate());
        return {...reader,lock:()=>access.lock(),dispose(){
          unregister();cancelExpiry();reader.dispose();
        }};
      }});
    unsubscribe=access.subscribe(s=>{if(!disposed&&s?.status==='unlocked')view?.revalidate();});
    stopAutoRefresh=refreshOnOpen(document,access,['command', 'depot', 'bots'],()=>{if(!reading)client?.refresh();},now);
    if(ledgerManual){
      if(document.getElementById('view-command')?.classList)panels=mountAccountPanels(document,root,access,now,()=>client?.refresh());
      ledgerReview=createLedgerManualView(root,{access,onValuation:m=>panels?.valuation(m)});

    }
    else if(!pionexOnly)ledgerReview=createLedgerView(root,{access});
  }catch{
    stopAutoRefresh();cancelExpiry();unregister();unsubscribe();ledgerReview?.dispose();panels?.dispose();
    try{client?.dispose();}catch{}
    root.textContent='Depotansicht nicht verfügbar. Bitte Seite neu laden.';
    return null;
  }
  return {dispose(){
    if(disposed)return;
    disposed=true;stopAutoRefresh();unsubscribe();access.lock();cancelExpiry();unregister();ledgerReview?.dispose();panels?.dispose();view.dispose();client=null;
  }};
}

if(typeof document!=='undefined'&&typeof window!=='undefined')mountDepotReadAccess(document,window,{pionexOnly:true,ledgerManual:true});
