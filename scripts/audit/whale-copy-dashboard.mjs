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
