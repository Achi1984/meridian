// Navigation within the current view. Destination panels arrive asynchronously.
const destinations={
 depot:[['Verlauf','.depot-history'],['Trades','.account-trades'],['Ledger','.ledger-manual'],['Bots','#command-bots-heading']],
 bots:[['ALGO','#algo-paper'],['Pionex','#bot-read-root'],['Laufstatus','#paper-status-panel'],['Scalper','#ai-scalper-panel'],['Wallets','#whale-copy']],
 strategies:[['Positionen','#okx-overview'],['Scanner','#spot-discovery-section'],['Archiv','#strategy-archive']]
};
const main=document.getElementById('app-main');
const nav=document.getElementById('nav');
function topOfView(){
 main.scrollTop=0;
 window.scrollTo(0,0);
}
nav.addEventListener('click',event=>{
 if(event.target.closest('button[data-v]'))topOfView();
});
for(const [name,targets] of Object.entries(destinations)){
 const view=document.getElementById('view-'+name);
 const strip=document.createElement('div');
 strip.className='quick-links';
 strip.setAttribute('role','group');
 strip.setAttribute('aria-label','Direkt zu');
 view.querySelector('h1').after(strip);
 const links=targets.map(([title,selector])=>{
   const button=document.createElement('button');
   button.type='button';
   button.textContent=title;
   button.onclick=()=>{
     const panel=view.querySelector(selector);
     if(!panel)return;
     if(panel.matches('details'))panel.open=true;
     if(!panel.hasAttribute('tabindex'))panel.tabIndex=-1;
     panel.focus({preventScroll:true});
     panel.scrollIntoView({block:'start'});
   };
   strip.append(button);
   return [button,selector];
 });
 function update(){
   for(const [button,selector] of links)button.hidden=!view.querySelector(selector);
 }
 new MutationObserver(update).observe(view,{childList:true,subtree:true});
 update();
}
