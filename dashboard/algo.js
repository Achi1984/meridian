// M19.89 • independent of the portfolio credential and the paper writer.
{
 const view=document.querySelector('#view-bots');
 const root=document.querySelector('#algo-paper').attachShadow({mode:'open'});
 const names=['Control','OI','Adaptive'];
 const rules=['Ausstieg nach 4 h','Bei steigendem Open Interest und Kursstärke auf 8 h verlängern','Bei OI- und Kursstärke stündlich neu prüfen, maximal 8 h'];
 const lock=1798758000000;
 const source='https://raw.githubusercontent.com/Achi1984/meridian/paper-m199-algo/m199/ALGO.md';
 function parse(raw){
   const data=JSON.parse(raw.split('```json\n')[1].split('\n```')[0]);
   if(data.schema!=='ALGO-199.1')throw Error();
   const accounts=names.map(n=>data.accounts[n]);
   const trades=accounts.map(a=>new Map(a.trades.map(t=>[t.signal,t.net])));
   const paired=[...trades[0].keys()].filter(t=>trades.every(m=>m.has(t)));
   return {last:data.last,paused:data.paused,gap:!!data.market.errors.length,count:paired.length,
     rows:accounts.map((a,i)=>{
       const p=a.position;
       if(trades[i].size!==a.trades.length||Math.abs(a.cash-1000-a.trades.reduce((v,t)=>v+t.net,0))>1e-6)throw Error();
       return {cash:a.cash,closed:a.trades.length,net:paired.reduce((v,t)=>v+trades[i].get(t),0),
         position:p?{qty:p.qty,ask:p.ask,due:p.signal+p.due*60000,warning:!!p.warning}:null};
     })};
 }
 const money=n=>n.toLocaleString('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2});
 const stamp=t=>new Date(t).toLocaleString('de-AT',{timeZone:'Europe/Vienna',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
 root.innerHTML=`<style>
 :host{display:block;margin:14px 0;color:#e3edf6;font:14px/1.45 system-ui;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
 section{background:#101d2d;border:1px solid #33475e;border-radius:16px;padding:14px}
 header{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
 h2,h3,p{margin:0}h2{font-size:18px}h3{font-size:16px;color:#83dfdb}
 button{background:#203b50;border:1px solid #50738b;border-radius:12px;color:inherit;padding:10px;min-height:44px;cursor:pointer}
 button:disabled{opacity:.6}
 #list{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:8px;margin:12px 0}
 article{background:#182b40;padding:12px;border-radius:10px}
 strong{display:block;font-size:19px;margin:4px 0}
 small,footer{display:block;color:#bbcbdc;font-size:13px;margin-top:6px}
 #state{color:#f9c779;margin-top:8px}#state.ok{color:#7ee2c1}
 </style><section><header><h2>ALGO · Paper</h2><button type="button">Aktualisieren</button></header>
 <p id="state" role="status"></p><div id="list"></div><footer></footer></section>`;
 const state=root.querySelector('#state'), list=root.querySelector('#list'), foot=root.querySelector('footer'), button=root.querySelector('button');
 const allowed=()=>!document.hidden&&!app.hidden&&!view.hidden&&access.isUnlocked()&&Date.now()<lock;
 let pending=null, data=null, failed=false;
 function reset(){
   pending?.abort();pending=null;button.disabled=false;list.replaceChildren();foot.textContent='';
   data=null;failed=false;state.className='';state.textContent=Date.now()>=lock?'2027 gesperrt':'';
 }
 function render(){
   const stale=Date.now()-data.last>1200000;
   const note=[failed&&'Abruf fehlgeschlagen',stale&&'Veraltet',data.paused&&'Pausiert',data.gap&&'Datenlücke'].filter(Boolean);
   state.className=note.length?'':'ok';
   state.textContent=[...note,'GitHub-Bericht','Prüfung '+stamp(data.last)+' Wien'].join(' · ');
   list.replaceChildren();
   data.rows.forEach((a,i)=>{
     const card=document.createElement('article');
     function line(tag,txt){const el=document.createElement(tag);el.textContent=txt;card.append(el)}
     line('h3',names[i]);line('strong',money(a.cash)+' USDT');
     line('p','Netto '+money(a.cash-1000)+' · '+a.closed+' abgeschlossen');
     const p=a.position;
     line('p',p?p.qty+' ALGO zu '+p.ask+' USDT · Prüfung '+stamp(p.due)+(p.warning?' · Ausstieg offen':''):'Keine offene Position');
     line('small',rules[i]);
     if(data.count)line('p','Vergleich netto '+money(a.net)+' USDT');
     list.append(card);
   });
   foot.textContent=(data.count?'Gemeinsam abgeschlossen: '+data.count+' · Vergleich nach Gebühren und Funding.':'Noch kein gemeinsamer Abschluss für den Ausstiegsvergleich.')+' Kontostände enthalten nur realisierte Ergebnisse.';
 }
 async function refresh(){
   if(!allowed())return reset();
   if(pending)return;
   const ctrl=pending=new AbortController();
   const timer=setTimeout(()=>ctrl.abort(),15000);
   button.disabled=true;
   if(!data)state.textContent='Konten werden geladen …';
   try{
     const res=await fetch(source,{credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal:ctrl.signal});
     if(!res.ok)throw Error();
     const d=parse(await res.text());
     if(!Number.isSafeInteger(d.last)||d.last<=0||d.last>=lock||d.last>Date.now()+60000||d.last<(data?.last||0)||
       !Number.isSafeInteger(d.count)||d.count<0||typeof d.paused!=='boolean'||typeof d.gap!=='boolean'||d.rows.length!==3||
       !d.rows.every(a=>Number.isFinite(a.cash)&&Number.isFinite(a.net)&&Number.isSafeInteger(a.closed)&&a.closed>=d.count&&
         (a.position===null||[a.position.qty,a.position.ask,a.position.due].every(x=>Number.isFinite(x)&&x>0))))throw Error();
     if(ctrl!==pending||!allowed())return;
     data=d;failed=false;render();
   }catch{
     if(ctrl!==pending||!allowed())return;
     failed=true;
     if(data)render();else state.textContent='ALGO-Daten nicht verfügbar';
   }finally{
     clearTimeout(timer);
     if(ctrl===pending){pending=null;button.disabled=false;if(!allowed())reset()}
   }
 }
 button.onclick=refresh;
 access.subscribe(s=>{if(s.status==='locked')reset()});
 for(const node of [app,view])new MutationObserver(refresh).observe(node,{attributes:true,attributeFilter:['hidden']});
 document.addEventListener('visibilitychange',refresh);
 setInterval(()=>{if(allowed())refresh();else reset()},60000);
 if(Date.now()<lock&&lock-Date.now()<2147483647)setTimeout(reset,lock-Date.now());
 refresh();
}
