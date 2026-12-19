// Synthetic browser acceptance: real index.html, real central gate and real Depot/Command view.
// All network traffic is intercepted and answered with generated bodies; no credentials or private endpoints.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {existsSync,mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {forwardCdpStartupRecoveryDiagnostic,withMobileChrome} from './helpers/v11-cdp.mjs';
import {startV11StaticServer} from './helpers/v11-static-server.mjs';

const chrome=[process.env.CHROME_BIN,'/usr/bin/google-chrome','/usr/bin/chromium'].find(path=>path&&existsSync(path));
const sizes=[{width:320,height:568},{width:390,height:844}];
const PASSWORD='synthetic-browser-gate-password';
const evidence=process.env.V11_DEPOT_EVIDENCE_DIR || process.env.V11_A2_EVIDENCE_DIR;
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));

test('V11 Depot Chrome: central unlock loads both Pionex surfaces automatically',{timeout:120000},async()=>{
  if(typeof WebSocket!=='function'){
    const env={...process.env};delete env.NODE_TEST_CONTEXT;
    const child=spawnSync(process.execPath,['--experimental-websocket',fileURLToPath(import.meta.url)],
      {env,encoding:'utf8',timeout:115000});
    assert.equal(child.status,0,String(child.stdout).slice(-2500)+String(child.stderr).slice(-1000));
    forwardCdpStartupRecoveryDiagnostic(child.stdout);
    const rows=child.stdout.split('\n').filter(line=>line.includes('V11_DEPOT_SIZE'));
    assert.equal(rows.length,sizes.length);rows.forEach(row=>console.log(row));return;
  }
  assert.ok(chrome,'Chrome required; this test must not silently skip');
  const hosted=await startV11StaticServer();
  try{
    if(evidence)mkdirSync(evidence,{recursive:true});
    for(const size of sizes){
      const result=await withMobileChrome(chrome,size.width,hosted.url,async call=>{
        const evaluate=async expression=>{
          const reply=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
          assert.ok(!reply.exceptionDetails,'browser exception '+JSON.stringify(reply.exceptionDetails));
          return reply.result?.value;
        };
        const key=async(name,code,keyCode)=>{
          const text=name==='Enter'?'\r':null;
          await call('Input.dispatchKeyEvent',{type:'keyDown',key:name,code,windowsVirtualKeyCode:keyCode,...(text?{text,unmodifiedText:text}:{})});
          await call('Input.dispatchKeyEvent',{type:'keyUp',key:name,code,windowsVirtualKeyCode:keyCode});
        };
        const counts={bots:0,dashboard:0,prices:0,history:0,commandHistory:0,pionexHistory:0};let failure=null;
        const cors=[{name:'Access-Control-Allow-Origin',value:'*'},{name:'Cache-Control',value:'no-store'}];
        call.onEvent('Fetch.requestPaused',event=>{void (async()=>{
          const url=event.request.url;
          if(event.request.method==='OPTIONS'){
            await call('Fetch.fulfillRequest',{requestId:event.requestId,responseCode:204,responseHeaders:[...cors,
              {name:'Access-Control-Allow-Methods',value:'GET'},{name:'Access-Control-Allow-Headers',value:'authorization,accept'}]});
            return;
          }
          if(url==='https://p01--achi-meridian--ttvk44grdlp7.code.run/api/private/scalpers'){
            assert.equal(event.request.method,'GET');
            const auth=Object.entries(event.request.headers).find(([key])=>key.toLowerCase()==='authorization');
            assert.ok(auth && auth[1]==='Bearer '+PASSWORD);
            await call('Fetch.fulfillRequest',{requestId:event.requestId,responseCode:503,responseHeaders:cors});
            return;
          }
          const kind=url.endsWith('/api/private/command-history')?'commandHistory':url.includes('asset-watch')?'bots':url.includes('/api/private/dashboard')?'dashboard':url.includes('portfolio-history')?'history':url.includes('pionex-history')?'pionexHistory':url.includes('binance.vision')?'prices':null;
          if(!kind)throw Error('unexpected request');
          counts[kind]++;
          const body=kind==='commandHistory'?{private:true,points:Array.from({length:360},(_,i)=>[Date.now()-(360-i)*300000,i>=120&&i<135?null:10500+45*Math.sin(i/23)])}:kind==='prices'?[]:kind==='history'||kind==='pionexHistory'?{points:[]}:{};
          await call('Fetch.fulfillRequest',{requestId:event.requestId,responseCode:200,
            responseHeaders:[...cors,{name:'Content-Type',value:'application/json'}],body:Buffer.from(JSON.stringify(body)).toString('base64')});
        })().catch(error=>{failure=error;});});
        await call('Fetch.enable',{patterns:[{urlPattern:'*/api/private/*',requestStage:'Request'},{urlPattern:'*binance.vision*',requestStage:'Request'}]});
        const describe="(()=>{const a=document.activeElement;return a?(a.id||a.getAttribute('data-v')||a.textContent.trim().slice(0,40)):''})()";
        // Real Tab navigation (forward, then backward from the sequential-focus start) until the target has focus.
        const tabTo=async(match,label)=>{
          const order=[];
          for(const [name,code,keyCode,shift] of [['Tab','Tab',9,0],['Tab','Tab',9,8]]){
            for(let i=0;i<120;i++){
              if(await evaluate(`(()=>{const a=document.activeElement;return !!a&&(${match})(a)})()`))return order;
              await call('Input.dispatchKeyEvent',{type:'keyDown',key:name,code,windowsVirtualKeyCode:keyCode,modifiers:shift});
              await call('Input.dispatchKeyEvent',{type:'keyUp',key:name,code,windowsVirtualKeyCode:keyCode,modifiers:shift});
              order.push(await evaluate(describe));
            }
          }
          assert.fail('Tab could not reach '+label+' at '+size.width+': '+order.join(' > '));
        };
        const isDepotButton=text=>`a=>a.tagName==='BUTTON'&&a.closest('#depot-read-root')&&a.textContent==${JSON.stringify(text)}`;
        const unlock=async()=>{
          await tabTo("a=>a.id==='app-access-password'",'password field');
          await call('Input.insertText',{text:PASSWORD});
          await key('Enter','Enter',13);
          for(let i=0;i<200&&await evaluate('document.getElementById("app").hidden');i++)await sleep(25);
          assert.equal(await evaluate('document.getElementById("app").hidden'),false,'keyboard unlock failed');
        };
        const snap=()=>evaluate(`(()=>{
          const root=document.getElementById('depot-read-root'),cmd=document.getElementById('command-portfolio');
          const view=document.getElementById('view-depot');
          const rects=[...document.querySelectorAll('#command-portfolio .portfolio-description,#command-portfolio [data-command-depot-status]')].map(n=>n.getBoundingClientRect());
          return {depot:root.querySelector('[data-state]')?.dataset.state,command:cmd.dataset.state,
            depotText:root.querySelector('[data-state]')?.textContent,ledgerText:root.querySelector('.ledger-manual')?.textContent,commandText:cmd.textContent,
            ledgerHidden:root.querySelector('.ledger-review')===null,
            overflow:document.documentElement.scrollWidth>innerWidth+1,
            targets:[...root.querySelectorAll('button')].filter(b=>b.getClientRects().length>0).every(b=>b.getBoundingClientRect().height>=44),
            overlap:rects.some((a,i)=>rects.slice(i+1).some(b=>a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom)),
            leak:/synthetic-browser-gate-password/.test(document.body.innerText)};
        })()`);
        const shot=async name=>{if(evidence){const image=await call('Page.captureScreenshot',{format:'png'});writeFileSync(join(evidence,'v11-depot-'+size.width+'-'+name+'.png'),Buffer.from(image.data,'base64'));}};
        const navKey=async view=>{
          await tabTo(`a=>a.getAttribute('data-v')==='${view}'&&!!a.closest('#nav')`,view+' navigation button');
          await key('Enter','Enter',13);
          assert.equal(await evaluate(`document.getElementById('view-${view}').hidden`),false,view+' view opened by keyboard Enter');
          await evaluate('window.scrollTo(0,0);true');
        };
        const showDepot=()=>navKey('depot'),showCommand=()=>navKey('command');

        await unlock();
        for(let i=0;i<200&&(await snap()).depot!=='unavailable';i++)await sleep(25);
        await showCommand();let s=await snap();
        assert.equal(s.command,'unavailable');assert.equal(s.overflow,false);assert.equal(s.overlap,false);
        await showDepot();s=await snap();assert.equal(s.depot,'unavailable');
        assert.equal(counts.dashboard,1);assert.equal(counts.pionexHistory,1);
        assert.equal(counts.prices,0);assert.equal(counts.history,1);

        // Keyboard activation of the single manual refresh CTA.
        await tabTo(isDepotButton('Depot aktualisieren'),'refresh button');
        // focus order inside the Depot controls: refresh, then lock
        await key('Tab','Tab',9);
        assert.equal(await evaluate("document.activeElement.textContent"),'Depot sperren','focus order: refresh then lock');
        await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9,modifiers:8});
        await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9,modifiers:8});
        assert.equal(await evaluate("document.activeElement.textContent"),'Depot aktualisieren','Shift+Tab returns to refresh');
        await key('Enter','Enter',13);
        for(let i=0;i<200&&(await snap()).depot==='loading';i++){if(failure)throw failure;await sleep(25);}
        assert.equal(counts.dashboard,2);assert.equal(counts.prices,0);assert.equal(counts.history,1);assert.equal(counts.pionexHistory,2,'one separate history read per manual refresh');
        s=await snap();
        assert.equal(s.depot,'unavailable');assert.match(s.depotText,/Nicht verfügbar/);
        assert.match(s.depotText,/Aktuell: unvollständig/);assert.match(s.depotText,/Pionex-Verlauf/);assert.doesNotMatch(s.depotText,/Ledger|OKX/);assert.match(s.ledgerText,/Ledger-Stand konnte nicht geladen/);
        assert.equal(s.overflow,false);assert.equal(s.targets,true);assert.equal(s.ledgerHidden,true,'Legacy Ledger review stays hidden');assert.equal(s.leak,false);
        await showCommand();s=await snap();
        assert.equal(s.command,'unavailable');assert.equal(s.overlap,false);assert.equal(s.overflow,false);
        await evaluate("document.querySelector('.command-trend').scrollIntoView({block:'center'})");
        await shot('command-week');
        for(let i=0;i<100 && !await evaluate("!!document.querySelector('.command-coverage')?.textContent");i++)await sleep(25);
        assert.match(await evaluate("document.querySelector('.command-coverage').textContent"),/Messzeitraum .*Auswahl 7 T/);
        assert.match(await evaluate("document.querySelector('.command-detail').textContent"),/Datenlücke/);
        await evaluate("document.querySelector('.command-trend').focus()");
        await key('ArrowLeft','ArrowLeft',37);
        assert.match(await evaluate("document.querySelector('.command-detail').textContent"),/USD/);
        await evaluate("document.querySelector('.command-ranges [data-days=\"1\"]').click()");
        assert.match(await evaluate("document.querySelector('.command-coverage').textContent"),/Auswahl 24 h/);
        await shot('command-history');

        // Shared lock, then re-unlock returns to not-loaded with prior private view cleared.
        await tabTo("a=>a.id==='app-access-lock'",'global lock button');
        await key('Enter','Enter',13);await sleep(100);
        assert.equal(await evaluate('document.getElementById("app").hidden'),true);
        s=await snap();assert.equal(s.depot,'locked');assert.equal(s.command,'locked');
        await unlock();await showDepot();s=await snap();
        for(let i=0;i<200&&(await snap()).depot!=='unavailable';i++)await sleep(25);
        assert.equal((await snap()).command,'unavailable');
        assert.equal(counts.dashboard,3);assert.equal(counts.pionexHistory,3);assert.equal(counts.prices,0);
        if(failure)throw failure;
        return {width:size.width,height:size.height,counts};
      },size.height);
      console.log('V11_DEPOT_SIZE '+JSON.stringify(result));
    }
  }finally{await hosted.close();}
});
