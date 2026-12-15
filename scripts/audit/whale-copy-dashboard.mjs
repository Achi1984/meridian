import assert from 'node:assert/strict';
import {withMobileChrome} from '../../test/helpers/v11-cdp.mjs';

const dashboard='https://achi1984.github.io/meridian/v11/#whale-copy';
const source='https://raw.githubusercontent.com/Achi1984/meridian/paper-dashboard-data/whale-copy-forward.json';
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));

async function evaluate(call,expression) {
  const result=await call('Runtime.evaluate',{expression,returnByValue:true});
  if(result.exceptionDetails) throw Error('Dashboard probe failed');
  return result.result.value;
}
// Run in the authenticated mobile page. Return layout measurements only.
async function walkTab(tab) {
  const view=document.getElementById('view-'+tab);
  const nav=document.getElementById('nav');
  nav.querySelector('[data-v="'+tab+'"]').click();
  const settle=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  await settle(1200);
  if(!view.checkVisibility() || document.querySelector('#app-access-gate')?.checkVisibility())
    throw Error('View unavailable');
  if(tab==='strategies'){
    const order=['#okx-open-risk','#okx-unconfirmed-risk','#overview-short-radar','#fib-bots','#spot-discovery-section','#solana-scanner-live','#strategy-archive'];
    const nodes=order.map(selector=>view.querySelector(selector));
    if(nodes.some((node,i)=>!node||(i&&!(nodes[i-1].compareDocumentPosition(node)&Node.DOCUMENT_POSITION_FOLLOWING))))
      throw Error('Strategy sections missing or out of order');
  }
  const results=[];
  for(const expanded of [false,true]){
    const opened=[];
    if(expanded){
      for(let depth=0;depth<15;depth++){
        const items=[...view.querySelectorAll('details:not([open])')].filter(el=>el.querySelector(':scope > summary')?.checkVisibility({contentVisibilityAuto:true}));
        if(!items.length)break;
        for(const el of items){el.open=true;opened.push(el);}
        await settle(100);
      }
    }
    if(tab==='strategies' && expanded){
      const panel=view.querySelector('#top100-paper-comparison');
      for(let attempt=0;attempt<40 && panel?.querySelectorAll('h4').length!==3;attempt++)await settle(250);
      if(!panel?.open || panel.querySelectorAll('h4').length!==3)throw Error('Three published paper accounts unavailable');
    }
    const root=document.scrollingElement;
    window.scrollTo({top:0,behavior:'instant'});
    let steps=0,maxOverflow=0,bottom=false,covered=null;
    for(;steps<3000;steps++){
      await settle(20);
      maxOverflow=Math.max(maxOverflow,root.scrollWidth-document.documentElement.clientWidth);
      if(root.scrollTop+root.clientHeight>=root.scrollHeight-2){
        await settle(300);
        if(root.scrollTop+root.clientHeight<root.scrollHeight-2)continue;
        bottom=true;
        const boxes=[...view.querySelectorAll('p,summary,a,button,li,canvas,h2,h3,small,td')].filter(el=>el.checkVisibility({contentVisibilityAuto:true})).map(el=>el.getBoundingClientRect()).filter(r=>r.height>0);
        const last=Math.max(...boxes.map(r=>r.bottom));
        covered=boxes.length?Math.max(0,Math.ceil(last-nav.getBoundingClientRect().top)):null;
        break;
      }
      window.scrollBy({top:Math.max(100,Math.floor(nav.getBoundingClientRect().top*.8)),behavior:'instant'});
    }
    results.push({tab,expanded,opened:opened.length,steps:steps+1,height:root.scrollHeight,maxOverflow,bottom,covered});
    for(const el of opened.reverse())el.open=false;
    if(!bottom)throw Error('Scroll traversal incomplete');
  }
  return results;
}

async function audit() {
  let requestId;
  await withMobileChrome(process.env.CHROME_PATH,390,dashboard,async call=>{
    let submitted=false;
    for(let i=0;i<100;i++){
      const visible=await evaluate(call,`(()=>{
        if(document.querySelector('#app-access-gate')?.checkVisibility()) return {locked:true};
        const tile=document.querySelector('#whale-copy');
        if(!tile?.checkVisibility())return null;
        const accounts=[...tile.querySelectorAll('.wc-accounts section')];
        if(accounts.length!==2)return null;
        return {accounts:accounts.map(el=>el.innerText),pnl:accounts.map(el=>[...el.querySelectorAll('.wc-pnl b')].map(b=>b.textContent)),width:tile.clientWidth,scroll:tile.scrollWidth,
          top:accounts.map(el=>el.getBoundingClientRect().top),text:tile.innerText,
          details:tile.querySelector('details')?.textContent,
          links:[...tile.querySelectorAll('a')].map(a=>a.href)};
      })()`);
      if(visible?.locked && !submitted){
        const password=process.env.MERIDIAN_DASHBOARD_READ_PASSWORD;
        if(!password) throw Error('Read access missing');
        const ok=await evaluate(call,`(()=>{
          if(location.href!==${JSON.stringify(dashboard)})return false;
          const input=document.querySelector('#app-access-password');
          if(input?.type!=='password')return false;
          input.value=${JSON.stringify(password)};input.form.requestSubmit();return true;
        })()`);
        if(!ok) throw Error('Read access form unavailable');
        submitted=true;
      }
      if(visible?.accounts){
        assert.ok(requestId,'Expected published journal response');
        const bytes=await call('Network.getResponseBody',{requestId});
        const s=JSON.parse(bytes.base64Encoded?Buffer.from(bytes.body,'base64').toString():bytes.body);
        const fmt=new Intl.NumberFormat('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2});
        for(const [i,key,label] of [[0,'direct','Direktkopie'],[1,'trend','Trendfilter']]){
          const a=s.summary[key];
          assert.deepEqual(visible.pnl[i],[a.realizedNet,a.openNet].map(v=>(v>0?'+':'')+fmt.format(v)));
          for(const part of [label,fmt.format(a.equity)+' USDT','Gewinn/Verlust realisiert','Gewinn/Verlust offen','Positionen '+a.open+' · Abschlüsse '+a.closed])
            assert.ok(visible.accounts[i].includes(part),'Account field mismatch');
        }
        assert.ok(visible.links.some(url=>url.endsWith('/whale-copy-receipts/'+s.receiptFile)));
        assert.ok(visible.text.includes(s.discovery.panel.filter(w=>s.discovery.candidates[w]?.paperEligible).length+' im Kopiertest'));
        assert.ok(visible.details.includes(new Intl.DateTimeFormat('de-AT',{timeZone:'Europe/Vienna',dateStyle:'short',timeStyle:'medium'}).format(s.checkedAt)));
        assert.ok(visible.width>0 && visible.scroll<=visible.width+1 && Math.abs(visible.top[0]-visible.top[1])<2);
        // Verify geometry and disclosure after a real tap without collecting private account text.
        const inspect=await evaluate(call,`(()=>{
          const tile=document.querySelector('#whale-copy');
          const details=tile.querySelector('details');
          const closed=!details.open;
          details.querySelector('summary').click();
          const usable=details.open && details.querySelector('a')?.checkVisibility();
          document.querySelector('#nav button[data-v="command"]').click();
          return closed && usable;
        })()`);
        assert.equal(inspect,true,'Wallet details should be collapsed and expandable');
        for(let tries=0;tries<40;tries++){
          const layout=await evaluate(call,`(()=>{
            const card=document.querySelector('#view-command .account-total');
            if(!card?.checkVisibility())return false;
            const summary=card.querySelector('.command-system > summary');
            return !!summary?.checkVisibility() && !summary.parentElement.open &&
              !!card.querySelector('.command-checks > div')?.checkVisibility() &&
              !!card.querySelector('.command-checks > button[data-tone]')?.checkVisibility() &&
              card.scrollWidth<=card.clientWidth+1;
          })()`);
          if(layout){
            for(const tab of ['command','depot','bots','strategies']){
              const walk=await call('Runtime.evaluate',{expression:'('+walkTab+')('+JSON.stringify(tab)+').then(result=>{window.__meridianScrollResult=result;},()=>{window.__meridianScrollResult=false;});void 0'});
              assert.ok(!walk.exceptionDetails);
              let result;
              for(let i=0;i<500;i++){
                result=await evaluate(call,'window.__meridianScrollResult');
                if(result!==undefined)break;
                await pause(250);
              }
              assert.ok(Array.isArray(result) && result.every(row=>row.bottom),'Incomplete traversal of '+tab);
              console.log('SCROLL',JSON.stringify(result));
              await evaluate(call,'delete window.__meridianScrollResult');
            }
            console.log('Verified Command overview and both wallet accounts at 390px against receipt',s.receiptFile);
            return;
          }
          await pause(250);
        }
        throw Error('Command mobile summary or its collapsed system details unavailable');
      }
      await pause(300);
    }
    throw Error('Published mobile wallet accounts unavailable');
  },844,async call=>{
    call.onEvent('Network.responseReceived',({requestId:id,response})=>{
      if(response.url===source && response.status===200) requestId=id;
    });
    await call('Network.enable');
  });
}
await audit();
