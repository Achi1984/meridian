import fs from 'node:fs';

const leaders = [
  '0xb695651daa495f59dd2725c6fe98322d8b51a92d',
  '0x418aa6bf98a2b2bc93779f810330d88cde488888',
  '0x051c2e6d49cf82ebc47f08f9b85800f94fc9693c'
];
const assets = ['BTC','ETH'];
const hl = 'https://api.hyperliquid.xyz/info';
const okx = 'https://www.okx.com/api/v5';
const fee = 0.0005;
const file = 'wallet-paper.json';
const state = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file)) : {
  start: Date.now(), leaders, copy: {balance:1000, positions:{}, closed:0},
  confirmation:{balance:1000, closed:0, decisions:{}}, signals:[], events:[], gaps:0, skipped:0
};
const acct = state.copy;
const sessionStart = Date.now();
state.windows??=[];
let window;
state.gaps++;
const seen = new Set();
const contract = {};
const tracked = new Map(Object.entries(state.leaderPositions??{}));
const equity = new Map();
function save(){
  state.leaderPositions=Object.fromEntries(tracked);
  state.asOf=Date.now();
  state.phase=state.error?'planned':'running';
  fs.writeFileSync(file+'.tmp', JSON.stringify(state));
  fs.renameSync(file+'.tmp',file);
}
async function json(url, options={}){
  const response=await fetch(url,{...options,signal:AbortSignal.timeout(5000)});
  if(!response.ok)throw Error('HTTP '+response.status);
  return response.json();
}
async function market(path,coin){
  const result=await json(okx+path+'instId='+coin+'-USDT-SWAP');
  if(result.code!=='0'||!result.data?.length)throw Error('missing OKX data');
  return result.data[0];
}
async function book(coin,received){
  let b;
  for(let attempt=0;attempt<4;attempt++){
    b=await market('/market/books?sz=1&',coin);
    if(+b.ts>=received)break;
    await new Promise(resolve=>setTimeout(resolve,150));
  }
  const bid=Number(b.bids[0][0]),ask=Number(b.asks[0][0]);
  if(!(bid>0 && ask>=bid && +b.ts>=received && +b.ts<=Date.now()+250 && Date.now()-b.ts<3000))throw Error('book timing or spread');
  return {bid,ask,ts:+b.ts,bidSize:+b.bids[0][1]*contract[coin],askSize:+b.asks[0][1]*contract[coin]};
}
async function apply(key,target,b,reason,sourceFill){
  const p=acct.positions[key]??{qty:0,entry:0};
  const delta=target-p.qty;
  if(Math.abs(delta)<1e-10)return;
  const price=delta>0?b.ask:b.bid;
  if(Math.abs(delta)>(delta>0?b.askSize:b.bidSize))throw Error('insufficient depth');
  const closed=p.qty*delta<0?Math.min(Math.abs(delta),Math.abs(p.qty)):0;
  const pnl=closed*Math.sign(p.qty)*(price-p.entry)-Math.abs(delta)*price*fee;
  acct.balance+=pnl;
  if(closed && (target===0||target*p.qty<0))acct.closed++;
  if(target===0)delete acct.positions[key];
  else {
    const entry=target*p.qty<=0?price:closed?p.entry:(p.entry*Math.abs(p.qty)+price*Math.abs(delta))/Math.abs(target);
    acct.positions[key]={qty:target,entry};
  }
  const event={key,at:b.ts,price,delta,pnl,reason};
  if(sourceFill){
    event.sourceFill=sourceFill;
    const sameSide=(delta>0 && sourceFill.side==='B') || (delta<0 && sourceFill.side==='A');
    if(sameSide && sourceFill.price>0){
      event.adverseBps=Math.sign(delta)*(price/sourceFill.price-1)*10000;
    }
  }
  state.events.push(event);
  state.events=state.events.slice(-1000);
}
async function fill(wallet,f,received){
  if(!assets.includes(f.coin)||+f.time<sessionStart||+f.time>received+250)return;
  const id=wallet+':'+f.coin+':'+f.tid;
  if(seen.has(id))return;
  seen.add(id);
  const key=wallet+':'+f.coin,prior=Number(f.startPosition);
  const after=prior+(f.side==='B'?1:-1)*Number(f.sz);
  if(!Number.isFinite(after)||!Number.isFinite(prior))return;
  if(!tracked.has(key) && prior!==0 && prior*after>=0)return;
  if(tracked.has(key) && Math.abs(tracked.get(key)-prior)>1e-7){
    if(acct.positions[key])await apply(key,0,await book(f.coin,received),'position gap');
    tracked.delete(key);state.skipped++;return;
  }
  if(prior===0||prior*after<0||Math.abs(after)>Math.abs(prior)){
    if(received-f.time<=5000)state.signals.push({wallet,coin:f.coin,side:after>0?'long':'short',received});
  }
  tracked.set(key,after);
  if(received-f.time>5000||Date.now()-received>5000){state.skipped++;return;}
  const modelEquity=equity.get(wallet);
  if(!(modelEquity>0))return;
  const b=await book(f.coin,received);
  const mid=(b.ask+b.bid)/2;
  const others=Object.entries(acct.positions).reduce((sum,[k,p])=>sum+(k===key?0:Math.abs(p.qty)*p.entry),0);
  const capital=Math.max(0,Math.min(1000,acct.balance));
  const maxQty=Math.min(capital/3,Math.max(0,capital-others))/mid;
  const target=Math.sign(after)*Math.min(Math.abs(after)*capital/modelEquity,maxQty);
  await apply(key,target,b,'wallet fill',{
    tradeId:f.tid, at:Number(f.time), received, side:f.side,
    price:Number(f.px)||null, size:Number(f.sz), positionBefore:prior, positionAfter:after
  });
}
async function compare(){
  const r=await json('https://raw.githubusercontent.com/Achi1984/meridian/paper-dashboard-data/short-radar.json');
  const study=r.marketTrend.entryComparison;
  const arm=study.pullback, c=state.confirmation;
  const entries=new Map((study.journal??[]).filter(row=>row.pullback==='entered')
    .map(row=>[row.quote?.observedAt,row]));
  await queue;
  for(const trade of [...(arm.trades??[]),...(arm.position?[arm.position]:[])]){
    if(trade.observedAt<state.start)continue;
    const id=String(trade.observedAt);
    if(!Object.hasOwn(c.decisions,id)){
      const row=entries.get(trade.observedAt);
      const cutoff=row?.decidedAt;
      const verified=row?.close===trade.signalClose && row?.side===trade.side &&
        Number.isSafeInteger(cutoff) && cutoff>=trade.signalClose && cutoff<=trade.observedAt;
      // The next tick seals coverage for a newly published entry.
      if(verified && window && cutoff>=window.start && cutoff>window.end)continue;
      const signal=verified && state.signals.findLast(s=>s.coin==='BTC' && s.side===trade.side &&
        s.received<=cutoff && cutoff-s.received<=900000);
      const covered=verified && state.windows.some(w=>w.start<=cutoff-900000 && w.end>=cutoff);
      c.decisions[id]={side:trade.side,accepted:Boolean(signal),coverage:signal?'confirmed':covered?'observed':'incomplete',
        decisionAt:verified?cutoff:null,signalReceivedAt:signal?.received,wallet:signal?.wallet,accounted:0};
    }
    const decision=c.decisions[id];
    if(!decision.accepted)continue;
    for(const part of trade.fills.slice(decision.accounted)){
      if(!Number.isFinite(part.pnlBeforeFundingUSDT))throw Error('invalid reference fill');
      c.balance+=part.pnlBeforeFundingUSDT;
      decision.accounted++;
    }
    if(trade.remaining===0&&!decision.closed){decision.closed=true;c.closed++;}
  }
}
let queue=Promise.resolve(), socket;
try{
  for(const coin of assets){
    const inst=await market('/public/instruments?instType=SWAP&',coin);
    if(inst.ctValCcy!==coin||!(Number(inst.ctVal)>0))throw Error('unexpected contract');
    contract[coin]=Number(inst.ctVal);
  }
  for(const user of leaders){
    const data=await json(hl,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({type:'clearinghouseState',user})});
    equity.set(user,Number(data.marginSummary.accountValue));
    const previousKeys=[...tracked.keys()].filter(key=>key.startsWith(user+':'));
    if(!previousKeys.length)continue;
    const fills=await json(hl,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
      type:'userFillsByTime',user,startTime:state.lastObserved??state.start
    })});
    for(const key of previousKeys){
      const coin=key.split(':')[1];
      const actual=Number(data.assetPositions.find(p=>p.position.coin===coin)?.position.szi??0);
      if(fills.length>=2000 || fills.some(f=>f.coin===coin) || Math.abs(actual-tracked.get(key))>1e-7){
        if(acct.positions[key])await apply(key,0,await book(coin,Date.now()),'unobserved wallet activity');
        tracked.delete(key);
      }
    }
  }
  socket=new WebSocket('wss://api.hyperliquid.xyz/ws');
  let ready=false, lost=false;
  const subscriptions=new Set();
  socket.onopen=()=>{ready=true;for(const user of leaders)socket.send(JSON.stringify({method:'subscribe',subscription:{type:'userFills',user}}));};
  socket.onclose=()=>{lost=true;};
  socket.onerror=()=>{lost=true;};
  socket.onmessage=({data})=>{
    const msg=JSON.parse(data),received=Date.now();
    if(msg.channel==='subscriptionResponse' && msg.data?.subscription?.type==='userFills'){
      subscriptions.add(msg.data.subscription.user);
      if(subscriptions.size===leaders.length && !window){
        window={start:received,end:received};state.windows.push(window);
      }
    }
    if(msg.channel!=='userFills'||msg.data.isSnapshot||!leaders.includes(msg.data.user.toLowerCase()))return;
    for(const f of msg.data.fills)queue=queue.then(()=>fill(msg.data.user.toLowerCase(),f,received)).catch(e=>{state.skipped++;state.lastSkip=e.message;});
  };
  for(let i=0;i<114;i++){
    await new Promise(resolve=>setTimeout(resolve,10000));
    if(lost||(!ready&&i>=1))throw Error('wallet stream disconnected');
    if(ready && i%3===0)socket.send(JSON.stringify({method:'ping'}));
    if(i%6===0){try{await compare();delete state.comparisonError;}catch(e){state.comparisonError=e.message;}}
    state.signals=state.signals.filter(s=>Date.now()-s.received<86400000);
    if(window)window.end=Date.now();
    state.lastObserved=window?.end??state.lastObserved;save();
  }
  if(!window)throw Error('subscriptions unconfirmed');
  delete state.error;
}catch(e){state.error=e.message;process.exitCode=1;}
finally{socket?.close();await queue;save();}
